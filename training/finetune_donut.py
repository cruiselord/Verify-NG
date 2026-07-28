import json
from pathlib import Path

from PIL import Image
from transformers import DonutProcessor, VisionEncoderDecoderModel
import torch
from torch.utils.data import Dataset


class DonutDataset(Dataset):
    def __init__(self, root_dir: str, split: str = "train", max_length: int = 512):
        self.root = Path(root_dir)
        self.split = split
        self.max_length = max_length

        self.image_dir = self.root / split / "images"
        self.label_dir = self.root / split / "labels"

        if not self.image_dir.exists() or not self.label_dir.exists():
            self.samples = []
            return

        self.samples = sorted(self.image_dir.glob("*"))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        img_path = self.samples[idx]
        label_path = self.label_dir / f"{img_path.stem}.json"

        image = Image.open(img_path).convert("RGB")
        with open(label_path) as f:
            label = json.load(f)

        task_prompt = "<s_verifing><s_nin>"
        target_json = json.dumps(label)
        target_sequence = f"{task_prompt}{target_json}</s_nin></s_verifing>"

        return {
            "image": image,
            "target_sequence": target_sequence,
        }


def collate_fn(batch, processor):
    images = [item["image"] for item in batch]
    target_sequences = [item["target_sequence"] for item in batch]

    pixel_values = processor(images, return_tensors="pt", padding=True).pixel_values

    labels = processor.tokenizer(
        target_sequences,
        padding=True,
        return_tensors="pt",
        max_length=512,
        truncation=True,
    ).input_ids

    return {
        "pixel_values": pixel_values,
        "labels": labels,
    }


def train():
    import sys
    doc_type = sys.argv[1] if len(sys.argv) > 1 else "nin"
    output_dir = f"./models/donut_{doc_type}_v1"
    data_dir = f"datasets/{doc_type}"

    processor = DonutProcessor.from_pretrained("naver-clova-ix/donut-base")
    model = VisionEncoderDecoderModel.from_pretrained("naver-clova-ix/donut-base")

    model.config.decoder_start_token_id = processor.tokenizer.convert_tokens_to_ids(["<s_verifing>"])[0] if False else processor.tokenizer.bos_token_id
    model.config.pad_token_id = processor.tokenizer.pad_token_id
    model.config.vocab_size = model.config.decoder.vocab_size

    train_dataset = DonutDataset(data_dir, split="train")
    val_dataset = DonutDataset(data_dir, split="val")

    if len(train_dataset) == 0:
        print(f"No training data found for {doc_type}. Add images and labels to {data_dir}/train/")
        return

    from torch.utils.data import DataLoader
    train_loader = DataLoader(
        train_dataset,
        batch_size=2,
        shuffle=True,
        collate_fn=lambda b: collate_fn(b, processor),
    )

    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)

    model.train()
    for epoch in range(10):
        total_loss = 0
        for batch in train_loader:
            pixel_values = batch["pixel_values"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(pixel_values=pixel_values, labels=labels)
            loss = outputs.loss

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            total_loss += loss.item()

        avg_loss = total_loss / len(train_loader)
        print(f"Epoch {epoch + 1}/10 - loss: {avg_loss:.4f}")

    model.save_pretrained(output_dir)
    processor.save_pretrained(output_dir)
    print(f"Model saved to {output_dir}")


if __name__ == "__main__":
    train()
