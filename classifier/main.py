import os
import time

import cv2
from opcua import Client, ua

import imageMod
import inference
import startModel1
from takepic_threading import ipcamCapture


def save_frame(path, frame):
    encoded, image = cv2.imencode(path.suffix, frame)
    if not encoded:
        raise OSError(f"無法編碼相機影像 {path}")
    path.write_bytes(image.tobytes())


def run_classifier(client, camera, model):
    node_prefix = 'ns=3;s="dbApplication".'
    camera_take_pic = client.get_node(f'{node_prefix}"CameraTakePic"')
    camera_result = client.get_node(f'{node_prefix}"CameraResult"')
    camera_stop = client.get_node(f'{node_prefix}"CameraStop"')
    camera_error = client.get_node(f'{node_prefix}"CameraError"')
    false_value = ua.DataValue(ua.Variant(False, ua.VariantType.Boolean))

    imageMod.PIC_DIR.mkdir(parents=True, exist_ok=True)
    for _ in range(5):
        frame = camera.getframe()
        if frame is not None and frame.size > 0:
            dummy_path = imageMod.PIC_DIR / "dummy.jpg"
            save_frame(dummy_path, frame)
            inference.infer(dummy_path, model)
            print("模型熱機完成")
            break
        time.sleep(0.1)
    else:
        print("警告：熱機階段無法取得影像")

    warning_count = 0
    image_path = imageMod.PIC_DIR / "pomelo.jpg"
    while True:
        while camera_error.get_value():
            camera_error.set_value(false_value)

        while camera_take_pic.get_value():
            frame = camera.getframe()
            if frame is None or frame.size == 0:
                warning_count += 1
                print(f"無法取得相機影像，連續 {warning_count} 次")
                if warning_count >= 5:
                    if not camera.request_usb_reset():
                        print("暫不重置相機 USB")
                    warning_count = 0
                time.sleep(1)
                continue

            warning_count = 0
            save_frame(image_path, frame)
            cropped_path = imageMod.crop(imageMod.rotate(image_path))
            result = inference.infer(cropped_path, model)
            product_id = result["class"]
            print(f"class={product_id} name={result['name']}")

            plc_result = -99 if product_id == 0 else product_id
            camera_result.set_value(ua.DataValue(ua.Variant(plc_result, ua.VariantType.Int16)))
            if product_id != 0:
                time.sleep(1)
                camera_take_pic.set_value(false_value)

        if camera_stop.get_value():
            print("分類器已停止")
            camera_stop.set_value(false_value)
            return


def main():
    plc_url = os.environ.get("FESTO_PLC_URL")
    if not plc_url:
        raise SystemExit("請設定 FESTO_PLC_URL 為產線的 OPC UA 位址")

    camera_index = int(os.environ.get("FESTO_CAMERA_INDEX", "0"))
    model = startModel1.load_model()
    camera = ipcamCapture(camera_index)
    client = Client(plc_url)
    client.connect()
    try:
        camera.start()
        run_classifier(client, camera, model)
    finally:
        camera.stop()
        client.disconnect()


if __name__ == "__main__":
    main()
