"""
Módulo de análise de vídeo clínico com MediaPipe Pose.

Este módulo é responsável por:
- processar vídeos clínicos frame a frame;
- detectar a pose humana com MediaPipe Pose;
- calcular o deslocamento do quadril entre frames consecutivos;
- identificar movimentos bruscos e imobilidade sustentada;
- classificar a gravidade do evento;
- gerar saída padronizada para o pipeline multimodal.
"""

import os
import json
import urllib.request
from datetime import datetime
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = str(BASE_DIR / "data" / "pose_landmarker.task")
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "pose_landmarker/pose_landmarker_lite/float16/latest/"
    "pose_landmarker_lite.task"
)

FPS = 30
MAX_FRAMES = 900          # 30 segundos
JANELA_IMOBILIDADE = 90  # 3 segundos consecutivos sem movimento

ORDEM_GRAVIDADE = {
    "normal": 0,
    "atenção": 1,
    "alto": 2,
    "crítico": 3
}


def _garantir_modelo():
    """
    Baixa o modelo MediaPipe se ainda não existir localmente.
    """
    if not os.path.exists(MODEL_PATH):
        print("Baixando modelo MediaPipe Pose...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Modelo baixado.")


def _classificar_deslocamento(deslocamento: float) -> str:
    """
    Classifica o deslocamento do quadril entre dois frames consecutivos.
    """
    if deslocamento < 0.01:
        return "imobilidade"
    elif deslocamento < 0.05:
        return "normal"
    elif deslocamento < 0.15:
        return "movimento_intenso"
    else:
        return "movimento_brusco"


def _definir_gravidade_final(eventos: list) -> str:
    """
    Retorna a maior gravidade encontrada entre os eventos detectados.
    """
    maior = "normal"
    for e in eventos:
        g = e["gravidade"]
        if ORDEM_GRAVIDADE.get(g, 0) > ORDEM_GRAVIDADE[maior]:
            maior = g
    return maior


def analisar_video_clinico(caminho_video: str) -> dict:
    """
    Analisa um vídeo clínico e detecta anomalias de movimentação.

    Parâmetros:
    - caminho_video: caminho para o arquivo de vídeo (.mp4 ou similar).

    Retorna um dicionário padronizado com tipo_dado, gravidade,
    timestamp, anomalias_detectadas e demais metadados.
    """

    _garantir_modelo()

    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.PoseLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.IMAGE
    )

    cap = cv2.VideoCapture(caminho_video)

    if not cap.isOpened():
        return {
            "tipo_dado": "video",
            "evento": "analise_de_video_clinico",
            "gravidade": "normal",
            "timestamp": datetime.now().isoformat(),
            "arquivo_video": caminho_video,
            "descricao": "Não foi possível abrir o arquivo de vídeo.",
            "anomalias_detectadas": []
        }

    frame_count = 0
    quadril_anterior = None
    eventos = []
    frames_imoveis_consecutivos = 0
    inicio_imobilidade = None

    with vision.PoseLandmarker.create_from_options(options) as detector:
        while cap.isOpened() and frame_count < MAX_FRAMES:
            ret, frame = cap.read()
            if not ret:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            resultado = detector.detect(mp_image)

            if resultado.pose_landmarks:
                landmarks = resultado.pose_landmarks[0]

                # Centro do quadril: média entre quadril esquerdo (23) e direito (24)
                qx = (landmarks[23].x + landmarks[24].x) / 2
                qy = (landmarks[23].y + landmarks[24].y) / 2

                if quadril_anterior is not None:
                    dx = qx - quadril_anterior[0]
                    dy = qy - quadril_anterior[1]
                    deslocamento = (dx**2 + dy**2) ** 0.5

                    # Ignora transições de cena (deslocamento impossível)
                    if deslocamento < 0.5:
                        classificacao = _classificar_deslocamento(deslocamento)

                        # Rastreia imobilidade consecutiva
                        if classificacao == "imobilidade":
                            if inicio_imobilidade is None:
                                inicio_imobilidade = frame_count
                            frames_imoveis_consecutivos += 1

                            # Registra apenas quando atingir o limite de 3 segundos
                            if frames_imoveis_consecutivos == JANELA_IMOBILIDADE:
                                eventos.append({
                                    "frame": inicio_imobilidade,
                                    "timestamp_seg": round(inicio_imobilidade / FPS, 2),
                                    "classificacao": "imobilidade_sustentada",
                                    "gravidade": "atenção",
                                    "duracao_seg": round(JANELA_IMOBILIDADE / FPS, 2)
                                })
                        else:
                            frames_imoveis_consecutivos = 0
                            inicio_imobilidade = None

                        # Movimento brusco: registra imediatamente
                        if classificacao == "movimento_brusco":
                            eventos.append({
                                "frame": frame_count,
                                "timestamp_seg": round(frame_count / FPS, 2),
                                "deslocamento": round(deslocamento, 4),
                                "classificacao": "movimento_brusco",
                                "gravidade": "alto"
                            })

                quadril_anterior = (qx, qy)

            frame_count += 1

    cap.release()

    gravidade_final = _definir_gravidade_final(eventos)

    return {
        "tipo_dado": "video",
        "evento": "analise_de_video_clinico",
        "gravidade": gravidade_final,
        "timestamp": datetime.now().isoformat(),
        "arquivo_video": caminho_video,
        "frames_processados": frame_count,
        "descricao": "Análise de movimentação de paciente via MediaPipe Pose.",
        "anomalias_detectadas": eventos
    }


if __name__ == "__main__":
    caminho = str(BASE_DIR / "data" / "videos" / "fisioterapia.mp4")
    resultado = analisar_video_clinico(caminho)

    # Salva o resultado
    caminho_saida = str(BASE_DIR / "outputs" / "resultado_video.json")
    os.makedirs(os.path.dirname(caminho_saida), exist_ok=True)
    with open(caminho_saida, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=4)

    print(json.dumps(resultado, ensure_ascii=False, indent=4))
    print(f"\nResultado salvo em {caminho_saida}")
