# Festo PyTorch 分類器

`main.py` 從相機取得影像，沿用產線的旋轉與裁切設定，以 EfficientNet-B0 辨識產品與顏色。PLC 透過原有的 OPC UA 節點接收產品類別編號。`newNull` 會回傳 `-99`，其餘類別回傳原有編號。

## 本機推論

在專案根目錄執行以下指令。範例需要一張已裁切的產品照片，並使用隨附的模型權重。

```sh
cd classifier
python -m pip install -r requirements.txt
python -c "from inference import infer; from startModel1 import load_model; print(infer('product.jpg', load_model()))"
```

## 產線啟動

在 `classifier` 目錄中，把 `FESTO_PLC_URL` 設為實際 OPC UA 位址，再執行 `python main.py`。

```sh
export FESTO_PLC_URL='opc.tcp://plc-host:4840'
python main.py
```

- `FESTO_CAMERA_INDEX` 預設為 `0`。
- `FESTO_MODEL_PATH` 可指定另一個相容的 `.pth`。預設使用 `main.py` 同目錄的 `multitask_effb0_final_torch.pth`。
- Linux 相機的 USB 自動重置使用 `sudo -n` 執行 `uhubctl`。可用 `FESTO_UHUBCTL` 指定執行檔路徑，用 `FESTO_USB_HUB` 和 `FESTO_USB_PORT` 設定對應的集線器與連接埠，預設分別為 `1-2.1` 和 `1`。
- 相機產生的影像儲存在 `classifier/Pic/`。
