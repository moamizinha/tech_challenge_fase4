"""
Demonstração da análise de vídeo clínico com MediaPipe Pose.

Este script:
1. Processa um vídeo clínico frame a frame;
2. Detecta movimentos bruscos e imobilidade sustentada via MediaPipe Pose;
3. Gera saída JSON em outputs/resultado_video.json;
4. Salva frames de evidência em outputs/frames_video/.
"""

import json
import sys
import cv2
from pathlib import Path


sys.path.append("src")

from video_analysis import analisar_video_clinico


CAMINHO_VIDEO = Path("data/videos/fisioterapia.mp4")
CAMINHO_SAIDA_JSON = Path("outputs/resultado_video.json")
CAMINHO_FRAMES = Path("outputs/frames_video")


def salvar_json(resultado: dict, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=4)


def salvar_frames_anomalos(caminho_video: Path, anomalias: list, caminho_saida: Path) -> None:
    """
    Extrai e salva como imagem os frames onde anomalias foram detectadas.
    """
    if not anomalias:
        return

    caminho_saida.mkdir(parents=True, exist_ok=True)

    frames_alvo = {a["frame"] for a in anomalias}

    cap = cv2.VideoCapture(str(caminho_video))
    frame_count = 0
    salvos = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        if frame_count in frames_alvo:
            anomalia = next(a for a in anomalias if a["frame"] == frame_count)
            nome = (
                f"frame_{frame_count:04d}"
                f"_{anomalia['classificacao']}"
                f"_{anomalia['timestamp_seg']}s.jpg"
            )
            cv2.imwrite(str(caminho_saida / nome), frame)
            salvos += 1

        frame_count += 1
        if frame_count > max(frames_alvo):
            break

    cap.release()
    print(f"Frames de evidência salvos: {salvos} em {caminho_saida}/")


def main() -> None:
    if not CAMINHO_VIDEO.exists():
        print("Vídeo não encontrado.")
        print(f"Coloque o arquivo neste caminho: {CAMINHO_VIDEO}")
        return

    print("\n==========================================")
    print("  DEMONSTRAÇÃO - ANÁLISE DE VÍDEO CLÍNICO")
    print("==========================================")
    print(f"\nVídeo: {CAMINHO_VIDEO}")
    print("Processando frames com MediaPipe Pose...\n")

    resultado = analisar_video_clinico(str(CAMINHO_VIDEO))

    print(f"Frames processados : {resultado['frames_processados']}")
    print(f"Gravidade final    : {resultado['gravidade']}")
    print(f"Anomalias detectadas: {len(resultado['anomalias_detectadas'])}")

    if resultado["anomalias_detectadas"]:
        print("\nDetalhe das anomalias:")
        for a in resultado["anomalias_detectadas"]:
            classificacao = a["classificacao"]
            timestamp = a["timestamp_seg"]
            gravidade = a["gravidade"]
            if classificacao == "movimento_brusco":
                print(f"  [{gravidade.upper()}] {classificacao} | {timestamp}s | deslocamento: {a['deslocamento']}")
            else:
                print(f"  [{gravidade.upper()}] {classificacao} | início: {timestamp}s | duração: {a['duracao_seg']}s")

    salvar_json(resultado, CAMINHO_SAIDA_JSON)
    print(f"\nJSON salvo em: {CAMINHO_SAIDA_JSON}")

    print("\nExtraindo frames de evidência...")
    salvar_frames_anomalos(CAMINHO_VIDEO, resultado["anomalias_detectadas"], CAMINHO_FRAMES)


if __name__ == "__main__":
    main()
