import torch
from PIL import Image
from torchvision import transforms


PRODUCT_VOCAB = [
    "newNull", "newPlate", "newBlackCover", "newWhiteCover",
    "newBlueCover", "processing", "newBlack", "newBlue", "newWhite",
]
COLOR_VOCAB = ["null", "plate", "black", "white", "blue"]

TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
    ),
])


def infer(img_path, model):
    with Image.open(img_path) as image:
        inputs = TRANSFORM(image.convert("RGB")).unsqueeze(0)

    device = next(model.parameters()).device
    with torch.inference_mode():
        product_logits, color_logits = model(inputs.to(device))
        product_prob = product_logits.softmax(dim=1)[0]
        color_prob = color_logits.softmax(dim=1)[0]

    product_id = int(product_prob.argmax().item())
    color_id = int(color_prob.argmax().item())
    product = PRODUCT_VOCAB[product_id]
    color = COLOR_VOCAB[color_id]
    product_conf = float(product_prob[product_id].item())

    return {
        "class": product_id,
        "name": product,
        "conf": product_conf,
        "product": product,
        "product_id": product_id,
        "product_conf": product_conf,
        "color": color,
        "color_id": color_id,
        "color_conf": float(color_prob[color_id].item()),
        "has_plate": int(color in {"black", "white", "blue"}),
    }
