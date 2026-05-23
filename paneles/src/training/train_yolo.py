from ultralytics import YOLO
import torch


def train_model():
    print("CUDA disponible:", torch.cuda.is_available())

    model = YOLO("yolov8n-seg.pt")

    model.train(
        data="paneles/dataset/data.yaml",
        epochs=80,
        imgsz=640,
        batch=4,
        device=0,   
        amp=False   
    )
if __name__ == "__main__":
    train_model()