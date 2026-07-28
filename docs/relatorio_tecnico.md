# Relatório Técnico - Tech Challenge Fase 4

## 1. Introdução

Este projeto tem como objetivo desenvolver uma solução multimodal aplicada ao contexto médico, integrando dados de áudio, vídeo, texto, sinais vitais e prescrições médicas para apoiar a identificação precoce de riscos clínicos, com módulo especializado em Depressão Pós-Parto (DPP).

A proposta simula um sistema de monitoramento preventivo capaz de analisar diferentes fontes de dados e gerar alertas automáticos para a equipe médica. A solução foi construída com finalidade acadêmica, utilizando dados simulados, arquivos estruturados e exemplos controlados para demonstrar o fluxo completo de análise e fusão multimodal.

## 2. Objetivo do Projeto

O objetivo principal é realizar a análise e fusão de dados médicos multimodais para detectar possíveis anomalias em pacientes.

A solução considera:

- análise de vídeos clínicos com detecção de pose via MediaPipe;
- processamento de áudios de consultas médicas;
- identificação de termos críticos em transcrições;
- análise de sinais vitais;
- análise de imagem de monitor multiparamétrico;
- análise de prescrições médicas simuladas;
- classificação de risco de Depressão Pós-Parto (DPP);
- geração de alertas automáticos;
- integração dos resultados em um pipeline multimodal.

## 3. Fluxo Multimodal da Solução

O fluxo da solução foi organizado em etapas:

1. Entrada dos dados simulados;
2. Análise de áudio e texto;
3. Análise de vídeo clínico (MediaPipe Pose);
4. Detecção de anomalias em sinais vitais;
5. Análise estruturada de imagem de monitor multiparamétrico;
6. Análise de prescrições médicas;
7. Classificação de risco DPP (módulo especializado);
8. Integração dos resultados;
9. Classificação da gravidade final;
10. Geração do alerta para a equipe médica.

O fluxo geral pode ser representado da seguinte forma:

```text
┌─────────────────────────────────────┐
│  1. ÁUDIO/TEXTO (Transcrição)       │  → termos críticos + negação + gravidade
├─────────────────────────────────────┤
│  2. VÍDEO (MediaPipe Pose)          │  → movimentos bruscos + imobilidade
├─────────────────────────────────────┤
│  3. SINAIS VITAIS (Imagem Monitor)  │  → FC, SpO2, PA, Temp, PVC, RESP
├─────────────────────────────────────┤
│  4. PRESCRIÇÕES MÉDICAS             │  → duplicidade, dose, suspensão
├─────────────────────────────────────┤
│  5. DPP (Matriz de Severidade)      │  → flags clínicas + nível de risco
└────────────┬────────────────────────┘
             │
             ▼
    ┌─────────────────────┐
    │ Pipeline Multimodal │
    │ (Gravidade = MAX)   │
    └────────┬────────────┘
             │
             ▼
    ┌─────────────────────┐
    │  Alerta Final para  │
    │   Equipe Médica     │
    └─────────────────────┘
```

## 4. Módulo de Áudio e Texto

O módulo de áudio e texto tem como objetivo analisar transcrições de consultas médicas.

A análise considera a identificação de termos críticos, como:

- falta de ar;
- dor no peito;
- desmaio;
- tontura;
- cansaço extremo;
- fadiga;
- fraqueza;
- dificuldade para falar;
- respiração ofegante;
- confusão mental.

Cada termo identificado é associado a uma categoria clínica e a um nível de gravidade, permitindo classificar o risco do paciente.

O módulo implementa:

- **Normalização de texto** — remoção de acentos e conversão para minúsculas;
- **Detecção de negação** — frases como "sem falta de ar" não geram alerta;
- **Remoção de duplicidade** — "cansaço extremo" impede que "cansaço" seja contado separadamente;
- **Priorização por tamanho** — termos mais longos são analisados primeiro.

Três modos de operação:

1. **Transcrições simuladas** (`run_audio_demo.py`) — análise via CSV;
2. **Áudio real + SpeechRecognition** (`run_real_audio_demo.py`) — Google Web Speech API;
3. **Áudio real + Azure** (`run_azure_audio_demo.py`) — Azure Speech-to-Text + Text Analytics.

A base de termos críticos está armazenada em:

```text
data/termos_criticos.csv
```

O módulo principal está implementado em:

```text
src/audio_analysis.py
```

## 5. Módulo de Vídeo

O módulo de vídeo analisa vídeos clínicos reais (sessões de fisioterapia ou movimentação de pacientes) utilizando **MediaPipe Pose** para detecção de pose humana.

A análise processa frames a 30 FPS e calcula o deslocamento do centro do quadril (landmarks 23 e 24) entre frames consecutivos, classificando:

| Deslocamento | Classificação | Gravidade |
|---|---|---|
| < 0.01 | Imobilidade | atenção (se > 3s consecutivos) |
| 0.01 – 0.05 | Movimento normal | normal |
| 0.05 – 0.15 | Movimento intenso | — |
| > 0.15 | Movimento brusco | alto |

Nos testes com vídeo real de fisioterapia (30 segundos, 900 frames), o módulo detectou **14 movimentos bruscos** em timestamps variados, todos classificados com gravidade **alto**.

O módulo principal está implementado em:

```text
src/video_analysis.py
```

O script de demonstração está em:

```text
run_video_demo.py
```

## 6. Detecção de Anomalias em Sinais Vitais

O módulo de detecção de anomalias analisa sinais vitais, como:

- frequência cardíaca;
- pressão arterial;
- saturação de oxigênio;
- temperatura corporal.

Regras de classificação:

| Sinal Vital | Condição | Gravidade |
|---|---|---|
| Frequência cardíaca | < 50 bpm | alto |
| Frequência cardíaca | > 120 bpm | alto |
| Pressão arterial | > 160/100 mmHg | alto |
| Pressão arterial | < 90/60 mmHg | atenção |
| Saturação de oxigênio | < 90% | **crítico** |
| Saturação de oxigênio | 90–93% | alto |
| Temperatura | ≥ 38 °C | atenção |
| Temperatura | < 35 °C | alto |

A base simulada está armazenada em:

```text
data/sinais_vitais_simulados.csv
```

O módulo principal está implementado em:

```text
src/anomaly_detection.py
```

## 7. Módulo de Imagem de Monitor Multiparamétrico

O módulo analisa imagem de monitor de sinais vitais, extraindo valores estruturados e aplicando regras de detecção de anomalias complementares (frequência respiratória e PVC).

Os sinais vitais extraídos da imagem do monitor:

| Parâmetro | Valor | Resultado |
|---|---|---|
| FC/ECG | 120 bpm | Alerta alto |
| SpO2 | 98% | Normal |
| RESP | 24 rpm | Alerta atenção |
| ETCO2 | 35 mmHg | Normal |
| PVC média | 14 mmHg | Alerta alto |
| TEMP | 36.7 °C | Normal |
| PNI | 119/79 mmHg | Normal |

O monitor também apresentou alertas visuais "FC ALTA" e "PVC ALTA", ambos classificados como **alto**.

O módulo principal está implementado em:

```text
src/vital_signs_image_analysis.py
```

## 8. Módulo de Prescrições Médicas

O módulo de análise de prescrições detecta anomalias em prescrições médicas, como:

- **Duplicidade** — mesmo medicamento prescrito duas vezes (crítico para alto risco);
- **Aumento de dose** — aumento expressivo, especialmente em medicamentos de alto risco;
- **Suspensão inesperada** — interrupção sem justificativa em tratamento ativo;
- **Medicamento de alto risco** — uso de fármacos que requerem atenção especial.

Medicamentos de maior atenção:

| Medicamento | Motivo de Atenção |
|---|---|
| Insulina | Alterações de dose podem causar risco metabólico |
| Heparina | Anticoagulante com risco em caso de duplicidade |
| Morfina | Opioide com risco associado ao aumento de dose |
| Midazolam | Sedativo com potencial risco respiratório |

Resultados de validação (100% de acerto):

| Prescrição | Medicamento | Tipo | Gravidade Detectada | Gravidade Esperada |
|---|---|---|---|---|
| PRESC_001 | Dipirona | sem_alteracao | normal | normal |
| PRESC_002 | Insulina | aumento_dose | alto | alto |
| PRESC_003 | Heparina | duplicidade | crítico | crítico |
| PRESC_004 | Morfina | aumento_dose | crítico | crítico |
| PRESC_005 | Losartana | sem_alteracao | normal | normal |
| PRESC_006 | Antibiótico | suspensao | alto | alto |
| PRESC_007 | Midazolam | aumento_dose | crítico | crítico |
| PRESC_008 | Paracetamol | aumento_dose | atenção | atenção |

O módulo principal está implementado em:

```text
src/prescription_analysis.py
```

## 9. Módulo de Depressão Pós-Parto (DPP)

O módulo especializado em DPP implementa uma **matriz de severidade** para classificar o risco de depressão pós-parto com base em flags clínicas detectadas em transcrições de consultas.

### 9.1. Níveis de Risco

| Nível | Rótulo | Gravidade Pipeline | Revisão Humana | Ação Clínica |
|---|---|---|---|---|
| HIGH_RISK | Alto Risco | **crítico** | Sempre obrigatória | Encaminhamento imediato para avaliação psiquiátrica. Contato ativo em 24h. |
| MONITORING | Monitorar | atenção | Condicional (< 75%) | Acompanhamento próximo em 1-2 semanas. Aplicar escala EPDS. |
| LOW_RISK | Baixo Risco | normal | Condicional (< 55%) | Monitoramento de rotina. Orientação sobre sinais de alerta. |

### 9.2. Flags Clínicas de Alto Risco

O sistema detecta **46+ frases** de alto risco organizadas em categorias:

- **Ideação suicida** — "vontade de morrer", "penso em morrer", "quero desaparecer";
- **Risco de dano ao bebê** — "machucar meu filho", "machucar o bebê", "abandonar o bebê";
- **Psicose puerperal** — "ouço vozes", "vejo coisas", "perdendo a sanidade";
- **Dissociação** — "saio do meu corpo", "não me reconheço no espelho", "não sou mais eu";
- **Automutilação** — "me machucar", "aperto meu braço";
- **Perda de controle** — "medo de mim mesma", "pensamentos horríveis".

### 9.3. Flags de Monitoramento

O sistema detecta **11 frases** de nível monitoramento:

- "choro sem motivo", "não sou boa mãe", "me sinto culpada";
- "ansiedade constante", "não consigo relaxar";
- "verificando se está respirando", "dias bons e dias ruins".

### 9.4. Termos Críticos DPP

A base de 36 termos críticos específicos para DPP está em:

```text
data/termos_criticos_dpp.csv
```

Abrange categorias: ideação suicida, dano ao bebê, psicose, dissociação, pensamentos intrusivos, perda de controle, automutilação, humor, culpa e ansiedade.

### 9.5. Regras de Escalada

O sistema aplica regras de salvaguarda clínica:

1. Flag HIGH_RISK + nível LOW_RISK → eleva para MONITORING ou HIGH_RISK;
2. Flag HIGH_RISK + nível MONITORING → eleva para HIGH_RISK se probabilidade ≥ 20%;
3. LOW_RISK nunca coexiste com flag clínica ativa;
4. Qualquer flag disparada → revisão humana obrigatória.

### 9.6. Pipeline de Áudio DPP (6 etapas)

```text
1. Ingestão        → Recebe áudio WAV ou texto JSON
2. Transcrição STT → faster-whisper (local) ou Azure AI Speech (nuvem)
3. NLP/Classificação → TF-IDF + LDA + Regressão Logística + flags clínicas
4. Risk Engine     → Calibração com StandardScaler + LogReg + regras de confiança
5. Salvaguarda     → Segunda camada: força revisão se flags ativas
6. Alerta          → Enfileira resultado para revisão humana
```

### 9.7. Resultados da Validação DPP

O checklist DPP foi executado com **15 cenários clínicos** (`data/cenarios_clinicos_dpp.csv`) cobrindo todos os níveis:

| Cenários | Acertos | Taxa |
|---|---|---|
| 15 | 14 | **93.3%** |

O único cenário não classificado corretamente (cenário 11: "Conflito trabalho-maternidade com culpa") expressava culpa de forma indireta ("Culpa por deixar o bebê"), sem corresponder exatamente a uma das frases monitoradas. Isso representa uma limitação conhecida da abordagem baseada em regras, que pode ser mitigada com modelos de NLP mais avançados (embeddings semânticos).

Os módulos estão implementados em:

```text
src/severity_matrix.py    — Matriz de severidade e classificação DPP
src/pipeline_spec.py      — Especificação do fluxo multimodal DPP
```

## 10. Pipeline Multimodal Integrado

O pipeline multimodal integra os seguintes módulos:

- áudio e texto (termos críticos gerais);
- vídeo clínico (MediaPipe Pose);
- imagem de monitor de sinais vitais;
- prescrições médicas;
- análise de risco DPP (módulo especializado).

O arquivo principal do pipeline é:

```text
src/multimodal_pipeline.py
```

### 10.1. Regra de Fusão

A gravidade final é definida pela **maior severidade** identificada entre todos os módulos:

```text
gravidade_final = MAX(áudio, vídeo, imagem, prescrições)
```

Hierarquia: `crítico > alto > atenção > normal`

### 10.2. Recomendações por Gravidade

| Gravidade | Recomendação | Prazo |
|---|---|---|
| Crítico | Acionar equipe médica imediatamente e priorizar atendimento | 0–24h |
| Alto | Encaminhar alerta para avaliação clínica urgente | 24–48h |
| Atenção | Manter paciente em observação e revisar sinais clínicos | Rotina |
| Normal | Sem anomalias relevantes detectadas no momento | — |

### 10.3. Exemplo de Saída Completa

```json
{
    "paciente_id": "PACIENTE_SIMULADO_001",
    "timestamp": "2026-07-28T...",
    "gravidade_final": "crítico",
    "recomendacao": "Acionar equipe médica imediatamente e priorizar atendimento.",
    "resultados_modulos": [
        { "tipo_dado": "audio_texto", "gravidade": "crítico" },
        { "tipo_dado": "video", "gravidade": "normal" },
        { "tipo_dado": "imagem_sinais_vitais", "gravidade": "alto" },
        { "tipo_dado": "prescricoes", "gravidade": "crítico" }
    ]
}
```

## 11. Implementação do Módulo de Áudio

O módulo de áudio foi implementado com três abordagens:

1. Análise de transcrições simuladas;
2. Análise de um arquivo de áudio real em formato WAV (SpeechRecognition);
3. Análise via Azure Speech-to-Text + Azure Text Analytics.

Na primeira abordagem, o sistema lê o arquivo:

```text
data/transcricoes_audio_simuladas.csv
```

Na segunda abordagem, foi utilizado o script `run_real_audio_demo.py`, que realiza:

```text
arquivo de áudio → transcrição automática → análise de termos críticos → classificação de risco
```

A transcrição obtida no teste com áudio real foi:

```text
paciente relata falta de ar tontura e cansaço extremo durante a consulta
```

O sistema identificou os seguintes termos críticos:

| Termo | Categoria | Gravidade |
|---|---|---|
| falta de ar | respiratório | crítico |
| tontura | neurológico | alto |
| cansaço extremo | geral | alto |

A gravidade final do módulo de áudio foi classificada como **crítico**.

Validação com 5 transcrições de teste: **100% de acerto** (5/5).

## 12. Implementação do Módulo de Sinais Vitais

O módulo de sinais vitais foi implementado a partir de duas fontes:

1. Base simulada em CSV (`data/sinais_vitais_simulados.csv`);
2. Imagem de monitor multiparamétrico (`data/images/monitor_sinais_vitais.png`).

Nesta versão acadêmica, os valores exibidos na imagem do monitor foram extraídos de forma estruturada assistida. Em uma evolução futura, essa etapa pode ser automatizada com OCR ou Azure Computer Vision.

Resultado da análise: gravidade **alto**, com 4 alertas detectados (FC alta, frequência respiratória elevada, PVC elevada, alertas visuais).

## 13. Implementação do Módulo de Prescrições

A execução do módulo validou todos os 8 cenários com **100% de acerto** entre gravidade detectada e esperada.

O resultado estruturado foi salvo em:

```text
outputs/resultado_prescricoes.json
```

## 14. Checklist Completo de Validação

O script `run_checklist_dpp.py` executa todas as verificações de forma integrada:

1. **Checklist DPP** — 15 cenários clínicos → 93.3% de acerto (14/15);
2. **Pipeline Multimodal** — execução completa → gravidade final: crítico;
3. **Matriz de Severidade DPP** — 8 exemplos de validação → 100% de acerto (8/8);
4. **Validação Áudio Geral** — 5 transcrições → 100% de acerto (5/5);
5. **Validação Prescrições** — 8 prescrições → 100% de acerto (8/8);
6. **Validação Imagem** — monitor multiparamétrico → gravidade alto (4 alertas).

O resultado consolidado é salvo em:

```text
outputs/resultado_checklist_dpp.json
```

## 15. Resultados Obtidos

### 15.1. Taxas de Acerto por Módulo

| Módulo | Total | Acertos | Taxa |
|---|---|---|---|
| Checklist DPP | 15 cenários | 14 | 93.3% |
| Matriz Severidade DPP | 8 exemplos | 8 | 100.0% |
| Áudio Geral | 5 transcrições | 5 | 100.0% |
| Prescrições | 8 prescrições | 8 | 100.0% |

### 15.2. Anomalias Detectadas

| Tipo de dado | Evento | Gravidade |
|---|---|---|
| Áudio/texto | Falta de ar | crítico |
| Áudio/texto | Dor no peito | crítico |
| Áudio/texto | Confusão mental | crítico |
| Áudio/texto | Tontura | alto |
| Áudio/texto | Cansaço extremo | alto |
| DPP | Ideação suicida ("vontade de morrer") | crítico |
| DPP | Risco de dano ao bebê ("machucar meu filho") | crítico |
| DPP | Psicose ("ouço vozes") | crítico |
| DPP | Dissociação ("saio do meu corpo") | crítico |
| DPP | Culpa materna ("me sinto culpada") | atenção |
| Sinais vitais | Frequência cardíaca elevada (120 bpm) | alto |
| Sinais vitais | PVC elevada (14 mmHg) | alto |
| Sinais vitais | Frequência respiratória elevada (24 rpm) | atenção |
| Vídeo | 14 movimentos bruscos detectados | alto |
| Prescrição | Duplicidade de Heparina | crítico |
| Prescrição | Aumento de Morfina (2→10 mg, 5x) | crítico |
| Prescrição | Aumento de Midazolam (5→15 mg, 3x) | crítico |
| Prescrição | Suspensão de Antibiótico | alto |

### 15.3. Saídas Geradas

| Arquivo | Descrição |
|---|---|
| `outputs/exemplos_alertas.json` | Alerta final do pipeline multimodal |
| `outputs/resultado_audio.json` | Análise de transcrições simuladas |
| `outputs/resultado_audio_real.json` | Análise de áudio real (SpeechRecognition) |
| `outputs/resultado_audio_azure.json` | Análise de áudio (Azure) |
| `outputs/resultado_prescricoes.json` | Análise de prescrições |
| `outputs/resultado_imagem_sinais_vitais.json` | Análise de imagem de monitor |
| `outputs/resultado_video.json` | Análise de vídeo (MediaPipe Pose) |
| `outputs/resultado_checklist_dpp.json` | Checklist completo DPP + validação |

## 16. Tecnologias Utilizadas

| Tecnologia | Uso no Projeto |
|---|---|
| Python 3.13 | Linguagem principal |
| CSV / JSON | Organização de dados e saídas |
| SpeechRecognition | Transcrição automática de áudio (Google Web Speech API) |
| MediaPipe Pose | Detecção de pose humana e análise de movimentação em vídeo |
| OpenCV | Processamento de vídeo frame a frame |
| Azure AI Speech Service | Transcrição de áudio em pt-BR |
| Azure Language Service | Análise de sentimento (provisionado) |
| Azure Container Apps | Deploy de microsserviços |
| Azure Storage Account | Armazenamento de modelos, dados e fila de revisão |
| Azure Functions + Event Grid | Pipeline assíncrono |
| GitHub | Versionamento de código |
| VS Code | Ambiente de desenvolvimento |

## 17. Limitações

A solução apresentada possui finalidade acadêmica e as seguintes limitações são conhecidas:

1. **Dados simulados** — os dados utilizados são simulados ou gerados para demonstração. O sistema não deve ser utilizado para diagnóstico médico real.

2. **Análise de imagem sem OCR** — a extração de sinais vitais da imagem do monitor utiliza valores estruturados manualmente. OCR automático (Azure Computer Vision, Tesseract) é uma evolução futura.

3. **Classificação baseada em regras** — as regras de classificação de áudio e DPP dependem de correspondência exata de frases. Expressões indiretas de risco (como "culpa por deixar o bebê" vs. "me sinto culpada") podem não ser detectadas. Modelos de NLP com embeddings semânticos (BERT, GPT) mitigariam essa limitação.

4. **Cenário DPP 11** — a taxa de acerto do checklist DPP é 93.3% (14/15). O cenário 11 ("Conflito trabalho-maternidade com culpa") não foi classificado corretamente por expressar culpa de forma indireta, sem corresponder a nenhuma frase monitorada.

5. **Sem validação clínica real** — os critérios de classificação não foram validados com profissionais de saúde ou protocolos hospitalares reais.

6. **Sem proteção de dados sensíveis** — em uma aplicação real, seria necessário implementar conformidade com LGPD/HIPAA, criptografia de dados de pacientes e controle de acesso.

7. **Modelo de ML não integrado** — a arquitetura prevê TF-IDF + LDA + Regressão Logística com calibração, mas a implementação atual utiliza apenas regras baseadas em flags clínicas.

## 18. Evolução Futura

- Integração direta com serviços Azure (Speech, Language, Computer Vision);
- OCR automático para leitura de monitores multiparamétricos;
- Modelos de ML para classificação de risco (TF-IDF + LDA + LogReg com calibração);
- Embeddings semânticos (BERT/GPT) para detecção de expressões indiretas de risco;
- Pipeline assíncrono com Azure Functions + Event Grid;
- Escala EPDS integrada ao fluxo de monitoramento DPP;
- Validação clínica com especialistas em saúde mental perinatal;
- Conformidade com LGPD/HIPAA para dados sensíveis de pacientes.

## 19. Conclusão

O projeto demonstra a viabilidade de uma solução multimodal para apoio ao monitoramento clínico preventivo, com módulo especializado em Depressão Pós-Parto.

A integração entre áudio, vídeo (MediaPipe Pose), sinais vitais, imagem de monitor e prescrições permite ampliar a capacidade de identificação de riscos e gerar alertas mais completos para a equipe médica.

O módulo DPP demonstrou eficácia na detecção de flags clínicas de alto risco (ideação suicida, risco de dano ao bebê, psicose puerperal, dissociação) com **93.3% de acerto** nos cenários de validação e **100% de acerto** na matriz de severidade.

A validação cruzada de todos os módulos confirmou:
- **100% de acerto** na análise de áudio geral (5/5 transcrições);
- **100% de acerto** na análise de prescrições (8/8 cenários);
- **100% de acerto** na matriz de severidade DPP (8/8 exemplos);
- **93.3% de acerto** no checklist DPP (14/15 cenários clínicos).

A implementação mostrou que é possível processar áudio real, detectar movimentação anômala em vídeo, analisar sinais vitais, verificar prescrições e classificar risco de DPP em um pipeline integrado, gerando alertas estruturados e acionáveis para equipes de saúde.

O resultado completo da validação está disponível em `outputs/resultado_checklist_dpp.json`.
