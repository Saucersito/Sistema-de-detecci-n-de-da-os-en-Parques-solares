import torch
import torch.nn as nn
import torchvision.transforms as transforms
import torchvision.models as models
import numpy as np
import cv2
import os

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

# ==============================
# MODELO 1 (BUENO / MALO)
# ==============================
MODEL_BIN_PATH = os.path.join(BASE_DIR, "models", "modelo_paneles_binario.pth")

model_bin = models.efficientnet_b0(weights=None)
model_bin.classifier[1] = nn.Linear(model_bin.classifier[1].in_features, 2)
model_bin.load_state_dict(torch.load(MODEL_BIN_PATH, map_location=DEVICE))
model_bin.to(DEVICE)
model_bin.eval()

# ==============================
# MODELO 2 (FALLAS)
# ==============================
MODEL_FAULT_PATH = os.path.join(BASE_DIR, "models", "modelo_paneles_fallas.pth")

model_fault = models.efficientnet_b0(weights=None)
model_fault.classifier[1] = nn.Linear(model_fault.classifier[1].in_features, 4)
model_fault.load_state_dict(torch.load(MODEL_FAULT_PATH, map_location=DEVICE))
model_fault.to(DEVICE)
model_fault.eval()

# ==============================
# TRANSFORMACIONES
# ==============================
transform = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

# ==============================
# CLASES
# ==============================
class_faults = ['GTA', 'Hotspots', 'String', 'suciedad']

# ==============================
# PARÁMETROS DE PRECISIÓN
# ==============================
BIN_THRESHOLD = 0.55        #  antes 0.45 → menos falsos "Malo"
FAULT_CONF_THRESHOLD = 0.65 #  exige confianza mínima en fallas
TEMPERATURE = 1.2           #  suaviza probabilidades (reduce overconfidence)

# ==============================
# FUNCIÓN PRINCIPAL
# ==============================
def clasificar_panel(panel_img):

    try:
        if panel_img is None or panel_img.size == 0:
            return "Bueno"

        panel_img_rgb = cv2.cvtColor(panel_img, cv2.COLOR_BGR2RGB)
        tensor = transform(panel_img_rgb).unsqueeze(0).to(DEVICE)

        # ==========================
        # MODELO 1 (BUENO / MALO)
        # ==========================
        with torch.no_grad():
            out_bin = model_bin(tensor) / TEMPERATURE
            probs_bin = torch.softmax(out_bin, dim=1)

        prob_malo = probs_bin[0][1].item()

        # más estricto → mejora precisión global
        if prob_malo < BIN_THRESHOLD:
            return "Bueno"

        # ==========================
        # MODELO 2 (FALLAS)
        # ==========================
        with torch.no_grad():
            out_fault = model_fault(tensor) / TEMPERATURE
            probs_fault = torch.softmax(out_fault, dim=1)
            conf, pred = torch.max(probs_fault, dim=1)

        conf = conf.item()
        fallo = class_faults[pred.item()]

        # filtro de confianza → evita falsos positivos
        if conf < FAULT_CONF_THRESHOLD:
            return "Bueno"

        return fallo

    except Exception as e:
        print("Error en clasificación:", e)
        return "Bueno"