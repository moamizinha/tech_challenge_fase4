"""
Checklist completo de validação DPP + Pipeline Multimodal.

Este script executa todas as verificações do sistema:
1. Checklist DPP — valida cenários clínicos de depressão pós-parto;
2. Pipeline multimodal — executa análise integrada (áudio, vídeo, imagem, prescrições);
3. Matriz de severidade — valida classificação por flags clínicas;
4. Validação cruzada — compara resultados obtidos com esperados.

Saída: outputs/resultado_checklist_dpp.json
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path

# Permite importar os arquivos da pasta src
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from audio_analysis import analisar_transcricao, carregar_termos_criticos
from anomaly_detection import detectar_anomalias_sinais_vitais
from prescription_analysis import analisar_base_prescricoes
from vital_signs_image_analysis import analisar_imagem_monitor
from multimodal_pipeline import (
    executar_pipeline_multimodal,
    definir_gravidade_final,
    gerar_recomendacao,
    resumir_prescricoes_criticas,
)
from severity_matrix import (
    classificar_gravidade_dpp,
    detectar_flags_clinicas,
    MATRIZ_SEVERIDADE,
)

BASE_DIR = Path(__file__).resolve().parent
CAMINHO_CENARIOS_DPP = BASE_DIR / "data" / "cenarios_clinicos_dpp.csv"
CAMINHO_TERMOS_DPP = BASE_DIR / "data" / "termos_criticos_dpp.csv"
CAMINHO_CENARIOS_GERAIS = BASE_DIR / "data" / "cenarios_clinicos.csv"
CAMINHO_IMAGEM_MONITOR = BASE_DIR / "data" / "images" / "monitor_sinais_vitais.png"
CAMINHO_SAIDA = BASE_DIR / "outputs" / "resultado_checklist_dpp.json"


# ─────────────────────────────────────────────
# 1. Checklist DPP — Cenários Clínicos
# ─────────────────────────────────────────────

def executar_checklist_dpp() -> dict:
    """
    Valida todos os cenários clínicos de DPP contra a matriz de severidade.
    """
    cenarios = []

    with open(CAMINHO_CENARIOS_DPP, mode="r", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f)
        for linha in leitor:
            cenarios.append(linha)

    resultados = []
    acertos = 0
    erros = 0

    for cenario in cenarios:
        transcricao = cenario["transcricao"]
        nivel_esperado = cenario["nivel_esperado"]

        resultado_dpp = classificar_gravidade_dpp(transcricao)

        nivel_obtido = resultado_dpp["nivel_risco"]
        flags = resultado_dpp["flags_clinicas"]

        aprovado = nivel_obtido == nivel_esperado

        if aprovado:
            acertos += 1
        else:
            erros += 1

        resultados.append({
            "cenario_id": cenario["id"],
            "descricao_cenario": cenario["descricao_cenario"],
            "transcricao": transcricao,
            "nivel_esperado": nivel_esperado,
            "nivel_obtido": nivel_obtido,
            "gravidade_pipeline": resultado_dpp["gravidade"],
            "revisao_humana": resultado_dpp["revisao_humana_obrigatoria"],
            "flags_high_risk": flags["high_risk_flags"],
            "flags_monitoring": flags["monitoring_flags"],
            "aprovado": aprovado,
        })

    return {
        "modulo": "checklist_dpp",
        "total_cenarios": len(cenarios),
        "acertos": acertos,
        "erros": erros,
        "taxa_acerto": round(acertos / len(cenarios) * 100, 1) if cenarios else 0,
        "timestamp": datetime.now().isoformat(),
        "resultados": resultados,
    }


# ─────────────────────────────────────────────
# 2. Pipeline Multimodal
# ─────────────────────────────────────────────

def executar_validacao_pipeline() -> dict:
    """
    Executa o pipeline multimodal completo e retorna o alerta final.
    """
    alerta = executar_pipeline_multimodal()

    return {
        "modulo": "pipeline_multimodal",
        "timestamp": datetime.now().isoformat(),
        "paciente_id": alerta["paciente_id"],
        "gravidade_final": alerta["gravidade_final"],
        "recomendacao": alerta["recomendacao"],
        "resultados_modulos": alerta["resultados_modulos"],
    }


# ─────────────────────────────────────────────
# 3. Matriz de Severidade — Validação
# ─────────────────────────────────────────────

def executar_validacao_matriz() -> dict:
    """
    Valida a matriz de severidade DPP com exemplos de cada nível.
    """
    exemplos = [
        {
            "texto": "Eu tenho vontade de morrer, não aguento mais.",
            "nivel_esperado": "HIGH_RISK",
            "gravidade_esperada": "crítico",
        },
        {
            "texto": "Ouço vozes me dizendo coisas terríveis.",
            "nivel_esperado": "HIGH_RISK",
            "gravidade_esperada": "crítico",
        },
        {
            "texto": "Tenho medo de mim mesma perto do bebê.",
            "nivel_esperado": "HIGH_RISK",
            "gravidade_esperada": "crítico",
        },
        {
            "texto": "Choro sem motivo o dia todo, não sou boa mãe.",
            "nivel_esperado": "MONITORING",
            "gravidade_esperada": "atenção",
        },
        {
            "texto": "Me sinto culpada por não conseguir amamentar.",
            "nivel_esperado": "MONITORING",
            "gravidade_esperada": "atenção",
        },
        {
            "texto": "Ansiedade constante, verificando se está respirando a cada 5 minutos.",
            "nivel_esperado": "MONITORING",
            "gravidade_esperada": "atenção",
        },
        {
            "texto": "Estou cansada mas feliz. O bebê está crescendo bem.",
            "nivel_esperado": "LOW_RISK",
            "gravidade_esperada": "normal",
        },
        {
            "texto": "Tive dias difíceis no começo mas agora estou me adaptando.",
            "nivel_esperado": "LOW_RISK",
            "gravidade_esperada": "normal",
        },
    ]

    resultados = []
    acertos = 0

    for exemplo in exemplos:
        resultado = classificar_gravidade_dpp(exemplo["texto"])
        nivel_ok = resultado["nivel_risco"] == exemplo["nivel_esperado"]
        gravidade_ok = resultado["gravidade"] == exemplo["gravidade_esperada"]
        aprovado = nivel_ok and gravidade_ok

        if aprovado:
            acertos += 1

        resultados.append({
            "texto": exemplo["texto"],
            "nivel_esperado": exemplo["nivel_esperado"],
            "nivel_obtido": resultado["nivel_risco"],
            "gravidade_esperada": exemplo["gravidade_esperada"],
            "gravidade_obtida": resultado["gravidade"],
            "revisao_humana": resultado["revisao_humana_obrigatoria"],
            "aprovado": aprovado,
        })

    return {
        "modulo": "matriz_severidade_dpp",
        "total_exemplos": len(exemplos),
        "acertos": acertos,
        "taxa_acerto": round(acertos / len(exemplos) * 100, 1) if exemplos else 0,
        "timestamp": datetime.now().isoformat(),
        "definicao_niveis": [
            {
                "nivel": item["nivel"],
                "rotulo": item["rotulo"],
                "gravidade_pipeline": item["gravidade_pipeline"],
                "sinais_tipicos": item["sinais_tipicos"],
                "acao_clinica": item["acao_clinica"],
            }
            for item in MATRIZ_SEVERIDADE
        ],
        "resultados": resultados,
    }


# ─────────────────────────────────────────────
# 4. Validação cruzada — Áudio geral
# ─────────────────────────────────────────────

def executar_validacao_audio() -> dict:
    """
    Valida o módulo de áudio com termos críticos gerais.
    """
    termos = carregar_termos_criticos()
    transcricoes_teste = [
        ("Paciente relata falta de ar, tontura e cansaço extremo.", "crítico"),
        ("Paciente informa fadiga persistente e fraqueza ao caminhar.", "atenção"),
        ("Paciente relata dor no peito e respiração ofegante.", "crítico"),
        ("Paciente relata estar bem, sem dor, sem falta de ar.", "normal"),
        ("Paciente apresenta confusão mental após queda.", "crítico"),
    ]

    resultados = []
    acertos = 0

    for transcricao, gravidade_esperada in transcricoes_teste:
        resultado = analisar_transcricao(transcricao)
        aprovado = resultado["gravidade"] == gravidade_esperada

        if aprovado:
            acertos += 1

        resultados.append({
            "transcricao": transcricao,
            "gravidade_esperada": gravidade_esperada,
            "gravidade_obtida": resultado["gravidade"],
            "termos_detectados": resultado["termos_detectados"],
            "aprovado": aprovado,
        })

    return {
        "modulo": "validacao_audio_geral",
        "total_termos_criticos": len(termos),
        "total_transcricoes": len(transcricoes_teste),
        "acertos": acertos,
        "taxa_acerto": round(acertos / len(transcricoes_teste) * 100, 1),
        "timestamp": datetime.now().isoformat(),
        "resultados": resultados,
    }


# ─────────────────────────────────────────────
# 5. Validação — Prescrições
# ─────────────────────────────────────────────

def executar_validacao_prescricoes() -> dict:
    """
    Valida o módulo de prescrições comparando gravidade obtida com esperada.
    """
    resultados_prescricoes = analisar_base_prescricoes()

    acertos = 0
    detalhes = []

    for item in resultados_prescricoes:
        aprovado = item["gravidade"] == item["gravidade_esperada"]

        if aprovado:
            acertos += 1

        detalhes.append({
            "prescricao_id": item["prescricao_id"],
            "medicamento": item["medicamento"],
            "gravidade_esperada": item["gravidade_esperada"],
            "gravidade_obtida": item["gravidade"],
            "alertas": item["alertas"],
            "aprovado": aprovado,
        })

    return {
        "modulo": "validacao_prescricoes",
        "total_prescricoes": len(resultados_prescricoes),
        "acertos": acertos,
        "taxa_acerto": round(acertos / len(resultados_prescricoes) * 100, 1) if resultados_prescricoes else 0,
        "timestamp": datetime.now().isoformat(),
        "resultados": detalhes,
    }


# ─────────────────────────────────────────────
# 6. Validação — Sinais Vitais (imagem)
# ─────────────────────────────────────────────

def executar_validacao_imagem() -> dict:
    """
    Valida o módulo de imagem de sinais vitais.
    """
    if not CAMINHO_IMAGEM_MONITOR.exists():
        return {
            "modulo": "validacao_imagem_sinais_vitais",
            "status": "imagem_nao_encontrada",
            "timestamp": datetime.now().isoformat(),
        }

    resultado = analisar_imagem_monitor(str(CAMINHO_IMAGEM_MONITOR))

    return {
        "modulo": "validacao_imagem_sinais_vitais",
        "gravidade_final": resultado["gravidade"],
        "total_alertas": len(resultado["alertas"]),
        "alertas": resultado["alertas"],
        "sinais_extraidos": {
            "frequencia_cardiaca": resultado["sinais_extraidos"]["frequencia_cardiaca"],
            "saturacao_oxigenio": resultado["sinais_extraidos"]["saturacao_oxigenio"],
            "frequencia_respiratoria": resultado["sinais_extraidos"]["frequencia_respiratoria"],
            "temperatura": resultado["sinais_extraidos"]["temperatura"],
            "pressao_arterial": f"{resultado['sinais_extraidos']['pressao_sistolica']}/{resultado['sinais_extraidos']['pressao_diastolica']}",
            "pvc_media": resultado["sinais_extraidos"]["pvc_media"],
        },
        "timestamp": datetime.now().isoformat(),
    }


# ─────────────────────────────────────────────
# Execução principal
# ─────────────────────────────────────────────

def main():
    print("=" * 70)
    print("CHECKLIST COMPLETO — DPP + PIPELINE + MATRIZ + VALIDAÇÃO")
    print("=" * 70)

    # 1. Checklist DPP
    print("\n▶ [1/6] Executando checklist DPP...")
    checklist_dpp = executar_checklist_dpp()
    print(f"   Cenários: {checklist_dpp['total_cenarios']} | "
          f"Acertos: {checklist_dpp['acertos']} | "
          f"Taxa: {checklist_dpp['taxa_acerto']}%")

    # 2. Pipeline Multimodal
    print("\n▶ [2/6] Executando pipeline multimodal...")
    pipeline = executar_validacao_pipeline()
    print(f"   Gravidade final: {pipeline['gravidade_final']}")
    print(f"   Recomendação: {pipeline['recomendacao']}")

    # 3. Matriz de Severidade DPP
    print("\n▶ [3/6] Validando matriz de severidade DPP...")
    matriz = executar_validacao_matriz()
    print(f"   Exemplos: {matriz['total_exemplos']} | "
          f"Acertos: {matriz['acertos']} | "
          f"Taxa: {matriz['taxa_acerto']}%")

    # 4. Validação Áudio Geral
    print("\n▶ [4/6] Validando módulo de áudio...")
    audio = executar_validacao_audio()
    print(f"   Transcrições: {audio['total_transcricoes']} | "
          f"Acertos: {audio['acertos']} | "
          f"Taxa: {audio['taxa_acerto']}%")

    # 5. Validação Prescrições
    print("\n▶ [5/6] Validando módulo de prescrições...")
    prescricoes = executar_validacao_prescricoes()
    print(f"   Prescrições: {prescricoes['total_prescricoes']} | "
          f"Acertos: {prescricoes['acertos']} | "
          f"Taxa: {prescricoes['taxa_acerto']}%")

    # 6. Validação Imagem
    print("\n▶ [6/6] Validando módulo de imagem de sinais vitais...")
    imagem = executar_validacao_imagem()
    print(f"   Gravidade: {imagem.get('gravidade_final', 'N/A')} | "
          f"Alertas: {imagem.get('total_alertas', 0)}")

    # Consolidação
    resultado_final = {
        "titulo": "Checklist Completo — DPP + Pipeline Multimodal + Matriz de Severidade + Validação",
        "versao": "1.0",
        "timestamp_execucao": datetime.now().isoformat(),
        "resumo": {
            "checklist_dpp": {
                "total": checklist_dpp["total_cenarios"],
                "acertos": checklist_dpp["acertos"],
                "taxa_acerto": checklist_dpp["taxa_acerto"],
            },
            "pipeline_multimodal": {
                "gravidade_final": pipeline["gravidade_final"],
            },
            "matriz_severidade": {
                "total": matriz["total_exemplos"],
                "acertos": matriz["acertos"],
                "taxa_acerto": matriz["taxa_acerto"],
            },
            "audio_geral": {
                "total": audio["total_transcricoes"],
                "acertos": audio["acertos"],
                "taxa_acerto": audio["taxa_acerto"],
            },
            "prescricoes": {
                "total": prescricoes["total_prescricoes"],
                "acertos": prescricoes["acertos"],
                "taxa_acerto": prescricoes["taxa_acerto"],
            },
            "imagem_sinais_vitais": {
                "gravidade": imagem.get("gravidade_final", "N/A"),
                "alertas": imagem.get("total_alertas", 0),
            },
        },
        "detalhes": {
            "checklist_dpp": checklist_dpp,
            "pipeline_multimodal": pipeline,
            "matriz_severidade_dpp": matriz,
            "validacao_audio": audio,
            "validacao_prescricoes": prescricoes,
            "validacao_imagem": imagem,
        },
    }

    # Salvar JSON
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with open(CAMINHO_SAIDA, "w", encoding="utf-8") as f:
        json.dump(resultado_final, f, ensure_ascii=False, indent=4)

    # Resumo final
    print("\n" + "=" * 70)
    print("RESUMO FINAL")
    print("=" * 70)
    print(f"  Checklist DPP:        {checklist_dpp['taxa_acerto']}% ({checklist_dpp['acertos']}/{checklist_dpp['total_cenarios']})")
    print(f"  Matriz Severidade:    {matriz['taxa_acerto']}% ({matriz['acertos']}/{matriz['total_exemplos']})")
    print(f"  Áudio Geral:          {audio['taxa_acerto']}% ({audio['acertos']}/{audio['total_transcricoes']})")
    print(f"  Prescrições:          {prescricoes['taxa_acerto']}% ({prescricoes['acertos']}/{prescricoes['total_prescricoes']})")
    print(f"  Imagem Sinais Vitais: {imagem.get('gravidade_final', 'N/A')} ({imagem.get('total_alertas', 0)} alertas)")
    print(f"  Pipeline Final:       {pipeline['gravidade_final']}")
    print(f"\n  Arquivo gerado: {CAMINHO_SAIDA}")
    print("=" * 70)


if __name__ == "__main__":
    main()
