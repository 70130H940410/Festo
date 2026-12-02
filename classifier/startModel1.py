import os
from pathlib import Path

import torch
from torch import nn
from torchvision import models

from inference import COLOR_VOCAB, PRODUCT_VOCAB


DEFAULT_MODEL_PATH = Path(__file__).with_name("multitask_effb0_final_torch.pth")


class MultiTaskEffNet(nn.Module):
    def __init__(self, num_products: int, num_colors: int):
        super().__init__()
        self.backbone = models.efficientnet_b0(weights=None)
        in_features = self.backbone.classifier[1].in_features
        self.backbone.classifier = nn.Identity()
        self.product_head = nn.Linear(in_features, num_products)
        self.color_head = nn.Linear(in_features, num_colors)

    def forward(self, inputs):
        features = self.backbone(inputs)
        return self.product_head(features), self.color_head(features)


def load_model():
    model_path = os.environ.get("FESTO_MODEL_PATH") or DEFAULT_MODEL_PATH
    state_dict = torch.load(model_path, map_location="cpu", weights_only=True)
    model = MultiTaskEffNet(len(PRODUCT_VOCAB), len(COLOR_VOCAB))
    model.load_state_dict(state_dict)
    model.eval()
    return model
