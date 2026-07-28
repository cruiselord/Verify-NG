import random
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

from training.augmentation import create_synthetic_forgery


IMAGE_SIZE = (224, 224)


class FraudDataset(Dataset):
    def __init__(self, real_images_dir: str, split: str = "train"):
        self.real_paths = sorted(Path(real_images_dir).glob("*.jpg")) + sorted(Path(real_images_dir).glob("*.png"))
        self.split = split

    def __len__(self):
        return len(self.real_paths) * 2

    def __getitem__(self, idx):
        real_idx = idx // 2
        is_fake = idx % 2 == 1

        img = cv2.imread(str(self.real_paths[real_idx]))
        if img is None:
            img = np.zeros((*IMAGE_SIZE, 3), dtype=np.uint8)
        img = cv2.resize(img, IMAGE_SIZE)

        if is_fake:
            forgery = create_synthetic_forgery(img)
            if forgery is not None:
                img = cv2.resize(forgery, IMAGE_SIZE)
            label = 1
        else:
            label = 0

        img = img.transpose(2, 0, 1).astype(np.float32) / 255.0
        return torch.tensor(img), torch.tensor(label, dtype=torch.long)


class FraudCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv_layers = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(128, 256, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        )
        self.classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 2),
        )

    def forward(self, x):
        x = self.conv_layers(x)
        x = self.classifier(x)
        return x


def train():
    data_dir = "./datasets/nin/images"
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    dataset = FraudDataset(data_dir, split="train")
    loader = DataLoader(dataset, batch_size=8, shuffle=True)

    model = FraudCNN().to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)

    model.train()
    for epoch in range(20):
        total_loss = 0
        correct = 0
        total = 0

        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)

            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            total_loss += loss.item()
            _, predicted = torch.max(outputs, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()

        acc = correct / total * 100
        print(f"Epoch {epoch + 1}/20 - loss: {total_loss / len(loader):.4f} - acc: {acc:.2f}%")

    torch.save(model.state_dict(), "../api/ml/weights/fraud_detector_v1.pth")
    print("Model saved to api/ml/weights/fraud_detector_v1.pth")


if __name__ == "__main__":
    train()
