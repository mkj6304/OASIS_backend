"""
Otolith Image Analyzer - Deep Learning Model Implementation
PyTorch-based implementation with Vision Transformer and EfficientNet options
Fixed & cleaned for runtime issues (scheduler signature, top5 accuracy, paths, json saving).
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as transforms
from torchvision import models
import timm  # PyTorch Image Models for Vision Transformer

import pandas as pd
import numpy as np
from PIL import Image
import os
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import albumentations as A
from albumentations.pytorch import ToTensorV2
from sklearn.model_selection import train_test_split
from tqdm import tqdm
import warnings
warnings.filterwarnings('ignore')


class Config:
    """Configuration for model training"""

    # Paths (fix OUTPUT_DIR path)
    IMAGE_DIR = "./Otolith_Images"
    METADATA_PATH = "./Datasets/indobis_otolith_full_details.csv"
    TAXONOMY_PATH = "./Datasets/WORMS_taxonomy1.csv"
    EDNA_PATH = "./Datasets/edna_50mb.fa"
    OUTPUT_DIR = "./Datasets/otolith_model_output"

    # Model parameters
    MODEL_TYPE = "efficientnet_b4"  # Options: "efficientnet_b4", "vit_base_patch16_224", "resnet50"
    IMG_SIZE = 384  # For EfficientNetB4
    BATCH_SIZE = 8
    NUM_EPOCHS = 50
    LEARNING_RATE = 1e-4
    WEIGHT_DECAY = 1e-5
    NUM_WORKERS = 4

    # Training parameters
    PATIENCE = 10  # Early stopping patience
    LABEL_SMOOTHING = 0.1
    DROPOUT_RATE = 0.3

    # Data split
    TRAIN_SPLIT = 0.7
    VAL_SPLIT = 0.15
    TEST_SPLIT = 0.15

    # Device
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Augmentation
    USE_AUGMENTATION = True
    AUGMENTATION_MULTIPLIER = 20  # Generate 20 versions per image


class OtolithDataset(Dataset):
    """Custom dataset for otolith images"""

    def __init__(self,
                 image_paths: List[str],
                 labels: List[int],
                 transform=None):
        self.image_paths = image_paths
        self.labels = labels
        self.transform = transform

    def __len__(self):
        return len(self.image_paths)

    def __getitem__(self, idx):
        # Load image
        image_path = self.image_paths[idx]
        image = Image.open(image_path).convert('RGB')
        image = np.array(image)

        # Apply transformations
        if self.transform:
            augmented = self.transform(image=image)
            image = augmented['image']

        label = int(self.labels[idx])

        return image, label


class DataAugmentation:
    """Data augmentation strategies for otolith images"""

    @staticmethod
    def get_train_transforms(img_size: int):
        """Heavy augmentation for training"""
        return A.Compose([
            A.Resize(img_size, img_size),
            A.HorizontalFlip(p=0.5),
            A.VerticalFlip(p=0.5),
            A.RandomRotate90(p=0.5),
            A.Rotate(limit=15, p=0.5),
            A.ShiftScaleRotate(
                shift_limit=0.1,
                scale_limit=0.1,
                rotate_limit=15,
                p=0.5
            ),
            A.OneOf([
                A.OpticalDistortion(distort_limit=0.1, p=1),
                A.GridDistortion(num_steps=5, distort_limit=0.1, p=1),
                A.ElasticTransform(alpha=1, sigma=50, alpha_affine=50, p=1),
            ], p=0.3),
            A.OneOf([
                A.GaussNoise(var_limit=(10.0, 50.0), p=1),
                A.GaussianBlur(blur_limit=(3, 5), p=1),
                A.MotionBlur(blur_limit=5, p=1),
            ], p=0.3),
            A.OneOf([
                A.RandomBrightnessContrast(
                    brightness_limit=0.2,
                    contrast_limit=0.2,
                    p=1
                ),
                A.CLAHE(clip_limit=4.0, p=1),
                A.HueSaturationValue(
                    hue_shift_limit=10,
                    sat_shift_limit=20,
                    val_shift_limit=20,
                    p=1
                ),
            ], p=0.3),
            A.CoarseDropout(
                max_holes=8,
                max_height=32,
                max_width=32,
                fill_value=0,
                p=0.2
            ),
            A.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            ),
            ToTensorV2()
        ])

    @staticmethod
    def get_val_transforms(img_size: int):
        """Simple transforms for validation"""
        return A.Compose([
            A.Resize(img_size, img_size),
            A.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            ),
            ToTensorV2()
        ])


class OtolithClassifier(nn.Module):
    """Deep learning model for otolith classification"""

    def __init__(self,
                 model_type: str,
                 num_classes: int,
                 pretrained: bool = True,
                 dropout: float = 0.3):
        super(OtolithClassifier, self).__init__()

        self.model_type = model_type

        if model_type == "efficientnet_b4":
            self.backbone = timm.create_model(
                'efficientnet_b4',
                pretrained=pretrained,
                num_classes=0  # Remove classification head
            )
            num_features = self.backbone.num_features  # 1792 for B4

        elif model_type == "vit_base_patch16_224":
            self.backbone = timm.create_model(
                'vit_base_patch16_224',
                pretrained=pretrained,
                num_classes=0
            )
            num_features = self.backbone.num_features  # 768 for ViT-Base

        elif model_type == "resnet50":
            self.backbone = models.resnet50(pretrained=pretrained)
            num_features = self.backbone.fc.in_features
            self.backbone.fc = nn.Identity()  # Remove classification head

        else:
            raise ValueError(f"Unknown model type: {model_type}")

        # Custom classification head
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(num_features, 512),
            nn.ReLU(),
            nn.Dropout(dropout / 2),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(dropout / 2),
            nn.Linear(256, num_classes)
        )

    def forward(self, x):
        features = self.backbone(x)
        output = self.classifier(features)
        return output

    def extract_features(self, x):
        """Extract features without classification"""
        with torch.no_grad():
            features = self.backbone(x)
        return features


class ModelTrainer:
    """Handles model training, validation, and evaluation"""

    def __init__(self, config: Config):
        self.config = config
        self.device = config.DEVICE
        self.best_val_accuracy = 0.0
        self.patience_counter = 0

        # Create output directory
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    def prepare_data(self):
        """Prepare dataset from metadata and images"""

        print("Loading metadata...")
        if not os.path.exists(self.config.METADATA_PATH):
            raise FileNotFoundError(f"Metadata CSV not found: {self.config.METADATA_PATH}")

        metadata = pd.read_csv(self.config.METADATA_PATH)

        # Create label mapping
        unique_species = metadata['scientific_name'].dropna().unique()
        self.num_classes = len(unique_species)
        # species -> idx
        self.label_to_idx = {species: idx for idx, species in enumerate(unique_species)}
        # idx -> species
        self.idx_to_label = {str(idx): species for species, idx in self.label_to_idx.items()}

        # Save label mapping (idx_to_label keys as strings for JSON safety)
        with open(os.path.join(self.config.OUTPUT_DIR, 'label_mapping.json'), 'w') as f:
            json.dump({
                'label_to_idx': self.label_to_idx,
                'idx_to_label': self.idx_to_label
            }, f, indent=2)

        # Prepare image paths and labels
        image_paths = []
        labels = []

        for _, row in metadata.iterrows():
            if pd.isna(row.get('otolithID')) or pd.isna(row.get('scientific_name')):
                continue
            otolith_id = str(row['otolithID']).replace('CMLRE/OTL/', '').strip()
            image_path = os.path.join(
                self.config.IMAGE_DIR,
                f"{otolith_id}.jpg"
            )

            if os.path.exists(image_path) and row['scientific_name'] in self.label_to_idx:
                image_paths.append(image_path)
                labels.append(self.label_to_idx[row['scientific_name']])

        print(f"Found {len(image_paths)} images for {self.num_classes} species")

        if len(image_paths) == 0:
            raise RuntimeError("No images found. Check IMAGE_DIR and metadata mapping.")

        # Data augmentation to increase dataset size
        if self.config.USE_AUGMENTATION:
            print(f"Applying data augmentation (multiplier: {self.config.AUGMENTATION_MULTIPLIER})")
            augmented_paths = image_paths * self.config.AUGMENTATION_MULTIPLIER
            augmented_labels = labels * self.config.AUGMENTATION_MULTIPLIER
        else:
            augmented_paths = image_paths
            augmented_labels = labels

        # Split data (use stratify only when >1 label per class - here we assume enough samples)
        test_size = (self.config.VAL_SPLIT + self.config.TEST_SPLIT)
        train_paths, temp_paths, train_labels, temp_labels = train_test_split(
            augmented_paths, augmented_labels,
            test_size=test_size,
            stratify=augmented_labels if len(set(augmented_labels)) > 1 else None,
            random_state=42
        )

        val_test_ratio = self.config.TEST_SPLIT / (self.config.VAL_SPLIT + self.config.TEST_SPLIT)
        val_paths, test_paths, val_labels, test_labels = train_test_split(
            temp_paths, temp_labels,
            test_size=val_test_ratio,
            stratify=temp_labels if len(set(temp_labels)) > 1 else None,
            random_state=42
        )

        print(f"Train: {len(train_paths)}, Val: {len(val_paths)}, Test: {len(test_paths)}")

        # Create datasets
        train_dataset = OtolithDataset(
            train_paths,
            train_labels,
            transform=DataAugmentation.get_train_transforms(self.config.IMG_SIZE)
        )

        val_dataset = OtolithDataset(
            val_paths,
            val_labels,
            transform=DataAugmentation.get_val_transforms(self.config.IMG_SIZE)
        )

        test_dataset = OtolithDataset(
            test_paths,
            test_labels,
            transform=DataAugmentation.get_val_transforms(self.config.IMG_SIZE)
        )

        # num_workers safety for Windows (0) and small environments
        num_workers = max(0, int(self.config.NUM_WORKERS))

        # Create dataloaders
        self.train_loader = DataLoader(
            train_dataset,
            batch_size=self.config.BATCH_SIZE,
            shuffle=True,
            num_workers=num_workers,
            pin_memory=True
        )

        self.val_loader = DataLoader(
            val_dataset,
            batch_size=self.config.BATCH_SIZE,
            shuffle=False,
            num_workers=num_workers,
            pin_memory=True
        )

        self.test_loader = DataLoader(
            test_dataset,
            batch_size=self.config.BATCH_SIZE,
            shuffle=False,
            num_workers=num_workers,
            pin_memory=True
        )

        return self.num_classes

    def build_model(self, num_classes: int):
        """Build and initialize model"""

        print(f"Building {self.config.MODEL_TYPE} model...")
        self.model = OtolithClassifier(
            model_type=self.config.MODEL_TYPE,
            num_classes=num_classes,
            pretrained=True,
            dropout=self.config.DROPOUT_RATE
        ).to(self.device)

        # Loss function with label smoothing (PyTorch >=1.10)
        self.criterion = nn.CrossEntropyLoss(
            label_smoothing=self.config.LABEL_SMOOTHING
        )

        # Optimizer
        self.optimizer = optim.AdamW(
            self.model.parameters(),
            lr=self.config.LEARNING_RATE,
            weight_decay=self.config.WEIGHT_DECAY
        )

        # Learning rate scheduler: keep backward-compatible handling for `verbose` kwarg
        try:
            # new PyTorch versions accept verbose
            self.scheduler = optim.lr_scheduler.ReduceLROnPlateau(
                self.optimizer,
                mode='min',
                factor=0.5,
                patience=5,
                min_lr=1e-7,
                verbose=True
            )
        except TypeError:
            # older versions may not accept verbose
            self.scheduler = optim.lr_scheduler.ReduceLROnPlateau(
                self.optimizer,
                mode='min',
                factor=0.5,
                patience=5,
                min_lr=1e-7
            )

        # Print model summary
        total_params = sum(p.numel() for p in self.model.parameters())
        trainable_params = sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        print(f"Total parameters: {total_params:,}")
        print(f"Trainable parameters: {trainable_params:,}")

    def train_epoch(self) -> Tuple[float, float]:
        """Train for one epoch"""

        self.model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        pbar = tqdm(self.train_loader, desc="Training")
        batch_count = 0
        for images, labels in pbar:
            images = images.to(self.device)
            labels = labels.to(self.device)

            # Forward pass
            self.optimizer.zero_grad()
            outputs = self.model(images)
            loss = self.criterion(outputs, labels)

            # Backward pass
            loss.backward()
            self.optimizer.step()

            # Statistics
            running_loss += loss.item()
            batch_count += 1
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()

            # Update progress bar (average loss per batch)
            avg_loss = running_loss / batch_count if batch_count > 0 else 0.0
            pbar.set_postfix({
                'loss': f'{avg_loss:.4f}',
                'acc': f'{100. * correct / total:.2f}%'
            })

        epoch_loss = running_loss / batch_count if batch_count > 0 else 0.0
        epoch_acc = 100. * correct / total if total > 0 else 0.0

        return epoch_loss, epoch_acc

    def validate(self, dataloader) -> Tuple[float, float, float]:
        """Validate model"""

        self.model.eval()
        running_loss = 0.0
        correct = 0
        total = 0
        top5_correct = 0
        batch_count = 0

        with torch.no_grad():
            for images, labels in tqdm(dataloader, desc="Validating"):
                images = images.to(self.device)
                labels = labels.to(self.device)

                outputs = self.model(images)
                loss = self.criterion(outputs, labels)

                running_loss += loss.item()
                batch_count += 1

                # Top-1 accuracy
                _, predicted = outputs.max(1)
                total += labels.size(0)
                correct += predicted.eq(labels).sum().item()

                # Top-5 accuracy (vectorized and robust)
                k = min(5, outputs.size(1))
                _, top5_pred = outputs.topk(k, dim=1)  # shape (B, k)
                # compare labels (B,) with top5_pred (B,k)
                matches = (top5_pred == labels.unsqueeze(1)).any(dim=1).sum().item()
                top5_correct += matches

        val_loss = running_loss / batch_count if batch_count > 0 else 0.0
        val_acc = 100. * correct / total if total > 0 else 0.0
        top5_acc = 100. * top5_correct / total if total > 0 else 0.0

        return val_loss, val_acc, top5_acc

    def train(self):
        """Full training loop"""

        print("\n" + "=" * 50)
        print("Starting Training")
        print("=" * 50 + "\n")

        history = {
            'train_loss': [],
            'train_acc': [],
            'val_loss': [],
            'val_acc': [],
            'val_top5_acc': []
        }

        for epoch in range(self.config.NUM_EPOCHS):
            print(f"\nEpoch {epoch + 1}/{self.config.NUM_EPOCHS}")
            print("-" * 50)

            # Train
            train_loss, train_acc = self.train_epoch()

            # Validate
            val_loss, val_acc, top5_acc = self.validate(self.val_loader)

            # Update learning rate: ReduceLROnPlateau expects a value to minimize (use val_loss)
            self.scheduler.step(val_loss)

            # Save history
            history['train_loss'].append(train_loss)
            history['train_acc'].append(train_acc)
            history['val_loss'].append(val_loss)
            history['val_acc'].append(val_acc)
            history['val_top5_acc'].append(top5_acc)

            print(f"\nTrain Loss: {train_loss:.4f}, Train Acc: {train_acc:.2f}%")
            print(f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.2f}%, Top-5 Acc: {top5_acc:.2f}%")

            # Save best model (based on val_acc)
            if val_acc > self.best_val_accuracy:
                self.best_val_accuracy = val_acc
                self.patience_counter = 0

                torch.save({
                    'epoch': epoch,
                    'model_state_dict': self.model.state_dict(),
                    'optimizer_state_dict': self.optimizer.state_dict(),
                    'val_acc': val_acc,
                    'num_classes': self.num_classes
                }, os.path.join(self.config.OUTPUT_DIR, 'best_model.pth'))

                print(f"✓ Saved new best model (Val Acc: {val_acc:.2f}%)")
            else:
                self.patience_counter += 1
                print(f"No improvement ({self.patience_counter}/{self.config.PATIENCE})")

            # Early stopping
            if self.patience_counter >= self.config.PATIENCE:
                print(f"\nEarly stopping triggered at epoch {epoch + 1}")
                break

        # Save training history
        pd.DataFrame(history).to_csv(
            os.path.join(self.config.OUTPUT_DIR, 'training_history.csv'),
            index=False
        )

        print("\n" + "=" * 50)
        print("Training Complete!")
        print(f"Best Validation Accuracy: {self.best_val_accuracy:.2f}%")
        print("=" * 50 + "\n")

    def evaluate(self):
        """Evaluate on test set"""

        print("\nEvaluating on test set...")

        # Load best model
        checkpoint_path = os.path.join(self.config.OUTPUT_DIR, 'best_model.pth')
        if not os.path.exists(checkpoint_path):
            raise FileNotFoundError(f"Best model not found: {checkpoint_path}")

        checkpoint = torch.load(checkpoint_path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])

        # Evaluate
        test_loss, test_acc, top5_acc = self.validate(self.test_loader)

        print(f"\nTest Results:")
        print(f"Test Loss: {test_loss:.4f}")
        print(f"Test Accuracy: {test_acc:.2f}%")
        print(f"Top-5 Accuracy: {top5_acc:.2f}%")

        # Save results
        results = {
            'test_loss': test_loss,
            'test_accuracy': test_acc,
            'top5_accuracy': top5_acc
        }

        with open(os.path.join(self.config.OUTPUT_DIR, 'test_results.json'), 'w') as f:
            json.dump(results, f, indent=2)


def main():
    """Main training pipeline"""

    # Configuration
    config = Config()

    print("=" * 70)
    print("Otolith Image Analyzer - Model Training")
    print("=" * 70)
    print(f"\nConfiguration:")
    print(f"  Model: {config.MODEL_TYPE}")
    print(f"  Image Size: {config.IMG_SIZE}")
    print(f"  Batch Size: {config.BATCH_SIZE}")
    print(f"  Epochs: {config.NUM_EPOCHS}")
    print(f"  Learning Rate: {config.LEARNING_RATE}")
    print(f"  Device: {config.DEVICE}")
    print(f"  Augmentation: {config.USE_AUGMENTATION}")
    print()

    # Initialize trainer
    trainer = ModelTrainer(config)

    # Prepare data
    num_classes = trainer.prepare_data()

    # Build model
    trainer.build_model(num_classes)

    # Train
    trainer.train()

    # Evaluate
    trainer.evaluate()

    print("\n✓ Training pipeline completed successfully!")


if __name__ == "__main__":
    main()
