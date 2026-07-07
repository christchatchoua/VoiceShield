"""Image model training: fine-tunes resnet18 on real/fake image folders.

Targets the 'DeepFake and Real Images' / DFD datasets. Accepts progress_cb and
abort_event for live MLOps telemetry.
"""
import os
import checkpoints
from config import settings

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def _count(folder):
    if not os.path.isdir(folder):
        return 0
    return sum(1 for f in os.listdir(folder) if f.lower().endswith(IMG_EXT))


def train_image_model(real_path=None, fake_path=None, validation_split=0.2,
                      epochs=5, progress_cb=None, abort_event=None):
    real_path = real_path or settings.image_real_path
    fake_path = fake_path or settings.image_fake_path

    n_real, n_fake = _count(real_path), _count(fake_path)
    total = n_real + n_fake
    if n_real == 0 or n_fake == 0:
        return {"status": "failed",
                "error": "Need images in both real and fake folders."}

    try:
        import torch
        from torch import nn, optim
        from torch.utils.data import DataLoader
        from torchvision import datasets, transforms, models
    except Exception as e:
        return {"status": "failed",
                "error": f"PyTorch/torchvision required for image training: {e}"}

    # Build an ImageFolder-style dataset from a temporary root linking the two dirs.
    root = os.path.join(settings.checkpoints_dir, "_image_dataset")
    os.makedirs(os.path.join(root, "real"), exist_ok=True)
    os.makedirs(os.path.join(root, "fake"), exist_ok=True)
    # symlink (or note) — here we assume user organized data/image/{real,fake}
    tfm = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    base_root = os.path.dirname(real_path)  # expects data/image with real/ fake/
    dataset = datasets.ImageFolder(base_root, transform=tfm)
    n_val = max(1, int(len(dataset) * validation_split))
    n_tr = len(dataset) - n_val
    train_ds, val_ds = torch.utils.data.random_split(
        dataset, [n_tr, n_val], generator=torch.Generator().manual_seed(42))
    train_dl = DataLoader(train_ds, batch_size=16, shuffle=True)
    val_dl = DataLoader(val_ds, batch_size=16)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    net = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    net.fc = nn.Linear(net.fc.in_features, 2)
    net = net.to(device)
    opt = optim.Adam(net.parameters(), lr=1e-4)
    crit = nn.CrossEntropyLoss()

    steps_total = epochs * len(train_dl)
    step = 0
    last_loss = None
    for epoch in range(epochs):
        net.train()
        for imgs, labels in train_dl:
            if abort_event is not None and abort_event.is_set():
                return {"status": "aborted", "epoch": epoch}
            imgs, labels = imgs.to(device), labels.to(device)
            opt.zero_grad()
            out = net(imgs)
            loss = crit(out, labels)
            loss.backward()
            opt.step()
            step += 1
            last_loss = float(loss.item())
            if progress_cb and step % 2 == 0:
                progress_cb(step, steps_total, None, last_loss, 0)

    # Validation accuracy
    net.eval()
    correct = tot = 0
    with torch.no_grad():
        for imgs, labels in val_dl:
            imgs, labels = imgs.to(device), labels.to(device)
            pred = net(imgs).argmax(1)
            correct += (pred == labels).sum().item()
            tot += labels.size(0)
    acc = correct / max(tot, 1)
    if progress_cb:
        progress_cb(steps_total, steps_total, acc, last_loss, 0)

    version = checkpoints.new_version("image")
    cpath = checkpoints.checkpoint_path("image", version)
    torch.save(net.state_dict(), cpath)
    checkpoints.register("image", version, cpath, accuracy=acc,
                         is_stable=True, activate=True,
                         details={"epochs": epochs, "classes": dataset.classes})
    return {"status": "completed", "version": version, "accuracy": acc,
            "total_samples": total, "classes": dataset.classes}


if __name__ == "__main__":
    print(train_image_model())
