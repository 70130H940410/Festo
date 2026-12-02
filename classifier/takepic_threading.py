import os
import subprocess
import threading
import time

import cv2


class ipcamCapture:
    def __init__(self, URL):
        self.URL = URL
        self.Frame = None
        self.status = False
        self.last_frame_time = 0.0
        self.capture = None

        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.uhubctl = os.environ.get("FESTO_UHUBCTL", "uhubctl")
        self.usb_hub = os.environ.get("FESTO_USB_HUB", "1-2.1")
        self.usb_port = os.environ.get("FESTO_USB_PORT", "1")

        self.usb_reset_event = threading.Event()
        self.last_usb_reset = float("-inf")
        self.usb_reset_count = 0

    def request_usb_reset(self):
        with self.lock:
            if self.stop_event.is_set():
                return False

            if self.usb_reset_event.is_set():
                return False

            # 最多自動重置 3 次，避免無限斷電
            if self.usb_reset_count >= 3:
                return False

            # 兩次重置至少間隔 30 秒
            now = time.monotonic()
            if now - self.last_usb_reset < 30:
                return False

            self.last_usb_reset = now
            self.usb_reset_count += 1
            self.status = False
            self.Frame = None
            self.usb_reset_event.set()

        print("已要求 USB 重置，第", self.usb_reset_count, "次")
        return True

    def reset_usb(self):
        self.clear_frame()

        # 同一個取像執行緒先釋放相機
        if self.capture is not None:
            self.capture.release()
            self.capture = None

        print("正在重啟相機 USB...")

        try:
            result = subprocess.run(
                [
                    "sudo", "-n",
                    self.uhubctl,
                    "--location", self.usb_hub,
                    "-p", self.usb_port,
                    "-a", "cycle",
                    "-d", "2"
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                timeout=15
            )

            if result.stdout:
                print(result.stdout)

            if result.returncode != 0:
                print("USB 重置失敗：", result.stderr)
            else:
                print("USB 重置指令完成，等待相機重新連接")

        except (OSError, subprocess.TimeoutExpired) as error:
            print("USB 重置未完成：", error)

        # 等待重新辨識；之後由原本迴圈重新開啟相機
        self.stop_event.wait(3.0)

    def start(self):
        if self.thread is not None and self.thread.is_alive():
            return

        self.stop_event.clear()
        self.thread = threading.Thread(
            target=self.queryframe,
            daemon=True
        )
        self.thread.start()
        print("ipcam started!")

    def stop(self):
        self.stop_event.set()

        if self.thread is not None:
            self.thread.join(timeout=5.0)
            if self.thread.is_alive():
                print("警告：相機讀取尚未結束，請勿建立另一個取像執行緒")
                return False

        print("ipcam stopped!")
        return True

    def getframe(self):
        with self.lock:
            # 沒有有效影像，或影像已超過 2 秒未更新
            if (
                not self.status
                or self.Frame is None
                or time.monotonic() - self.last_frame_time > 2.0
            ):
                return None

            return self.Frame.copy()

    def clear_frame(self):
        with self.lock:
            self.status = False
            self.Frame = None

    def queryframe(self):
        try:
            while not self.stop_event.is_set():
                if self.usb_reset_event.is_set():
                    self.usb_reset_event.clear()
                    self.reset_usb()
                    continue

                try:
                    if self.capture is None:
                        print("正在開啟相機：", self.URL)
                        self.capture = cv2.VideoCapture(self.URL)
                        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

                    ok, frame = self.capture.read()

                    if ok and frame is not None and frame.size > 0:
                        with self.lock:
                            recovered = not self.status
                            self.Frame = frame
                            self.status = True
                            self.last_frame_time = time.monotonic()

                        if recovered:
                            print("相機已取得有效影像")

                        continue

                except cv2.error as error:
                    print("相機讀取錯誤：", error)

                # 失敗後清掉影像，避免回傳舊照片
                self.clear_frame()

                # 由同一個執行緒釋放，再重新開啟
                if self.capture is not None:
                    self.capture.release()
                    self.capture = None

                print("相機無影像，等待 2 秒後重新連線")
                if self.stop_event.wait(2.0):
                    break

        finally:
            self.clear_frame()
            if self.capture is not None:
                self.capture.release()
                self.capture = None
