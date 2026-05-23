import torch
import torch.nn as nn
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader, WeightedRandomSampler, random_split, Subset
import os
from sklearn.metrics import confusion_matrix, classification_report

# ==============================
# CONFIG
# ==============================

DATA_DIR = "dataset/panel_classification"

BATCH_SIZE = 16
EPOCHS = 20
LR = 0.0003
PATIENCE = 5  # 🔥 early stopping

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ==============================
# TRANSFORMACIONES
# ==============================

transform_train = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomRotation(15),
    transforms.RandomHorizontalFlip(),
    transforms.ColorJitter(brightness=0.3, contrast=0.3),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406],
                         [0.229, 0.224, 0.225])
])

transform_val = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406],
                         [0.229, 0.224, 0.225])
])

# ==============================
# DATASET
# ==============================

base_dataset = datasets.ImageFolder(DATA_DIR)

train_size = int(0.8 * len(base_dataset))
val_size = len(base_dataset) - train_size

train_subset, val_subset = random_split(base_dataset, [train_size, val_size])

train_data = Subset(
    datasets.ImageFolder(DATA_DIR, transform=transform_train),
    train_subset.indices
)

val_data = Subset(
    datasets.ImageFolder(DATA_DIR, transform=transform_val),
    val_subset.indices
)

class_names = base_dataset.classes
print("Clases detectadas:", class_names)

# ==============================
# BALANCEO
# ==============================

labels = [base_dataset.samples[i][1] for i in train_subset.indices]
class_counts = torch.bincount(torch.tensor(labels))

print("Cantidad por clase:", class_counts.tolist())

weights = torch.tensor([1.0, 2.5]).to(DEVICE)

class_weights = 1. / class_counts.float()
sample_weights = class_weights[torch.tensor(labels)]
sampler = WeightedRandomSampler(sample_weights, len(sample_weights))

train_loader = DataLoader(train_data, batch_size=BATCH_SIZE, sampler=sampler)
val_loader = DataLoader(val_data, batch_size=BATCH_SIZE)

# ==============================
# MODELO
# ==============================

model = models.efficientnet_b0(weights="DEFAULT")
model.classifier[1] = nn.Linear(1280, 2)
model = model.to(DEVICE)

# ==============================
# LOSS + OPTIMIZADOR
# ==============================

criterion = nn.CrossEntropyLoss(weight=weights)
optimizer = torch.optim.Adam(model.parameters(), lr=LR)

# ==============================
# ENTRENAMIENTO
# ==============================

best_acc = 0
epochs_no_improve = 0

for epoch in range(EPOCHS):

    model.train()
    total_loss = 0

    for images, labels_batch in train_loader:
        images, labels_batch = images.to(DEVICE), labels_batch.to(DEVICE)

        outputs = model(images)
        loss = criterion(outputs, labels_batch)

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        total_loss += loss.item()

    # -------- VALIDACIÓN --------
    model.eval()

    correct = 0
    total = 0

    all_preds = []
    all_labels = []

    with torch.no_grad():
        for images, labels_batch in val_loader:
            images, labels_batch = images.to(DEVICE), labels_batch.to(DEVICE)

            outputs = model(images)
            probs = torch.softmax(outputs, dim=1)

            # 🔥 umbral optimizado
            preds = (probs[:, 1] > 0.45).long()

            correct += (preds == labels_batch).sum().item()
            total += labels_batch.size(0)

            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels_batch.cpu().numpy())

    acc = correct / total if total > 0 else 0

    cm = confusion_matrix(all_labels, all_preds)

    print(f"\nEpoch {epoch+1}/{EPOCHS}")
    print(f"Loss: {total_loss:.4f} | Val Acc: {acc:.4f}")
    print("Confusion Matrix:")
    print(cm)

    print("\nClassification Report:")
    print(classification_report(all_labels, all_preds, target_names=class_names))

    # ==========================
    # 🔥 GUARDAR MEJOR MODELO
    # ==========================

    if acc > best_acc:
        best_acc = acc
        epochs_no_improve = 0

        os.makedirs("models", exist_ok=True)
        torch.save(model.state_dict(), "models/modelo_paneles.pth")

        print("✅ Mejor modelo guardado")
    else:
        epochs_no_improve += 1

    # ==========================
    # 🔥 EARLY STOPPING
    # ==========================

    if epochs_no_improve >= PATIENCE:
        print("⛔ Early stopping activado")
        break

print(f"\n🔥 Mejor accuracy alcanzado: {best_acc:.4f}")