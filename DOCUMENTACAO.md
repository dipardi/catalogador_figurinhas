# Trabalho Final de Tópicos Avançados — IA ou Robótica
**Instituto Federal Sul-rio-grandense — Campus Santana do Livramento**

---

## 1. Descrição do Problema

Colecionar figurinhas de álbuns como o Panini da Copa do Mundo é uma atividade popular, mas catalogar manualmente quais figurinhas já foram coladas e quais estão repetidas é um processo lento e sujeito a erros. O colecionador precisa folhear o álbum, comparar figurinha por figurinha e manter algum controle manual. O projeto propõe automatizar completamente esse processo usando Inteligência Artificial e visão computacional.

---

## 2. Explicação da Solução Proposta

Foi desenvolvido um sistema de catalogação inteligente que utiliza a câmera de um smartphone como entrada de vídeo. O usuário posiciona uma figurinha na frente da câmera e o sistema identifica automaticamente o jogador em tempo real, exibindo informações como nome, país, clube, posição, idade e altura. O sistema também registra quantas cópias da figurinha o usuário possui no banco de dados.

O sistema combina três tecnologias de Inteligência Artificial:
- **OCR (Reconhecimento Ótico de Caracteres)** para ler o texto das figurinhas comuns
- **ORB Feature Matching (OpenCV)** para identificar as figurinhas de brasão (brilhantes/foil), que não possuem texto legível
- **YOLOv8** para detectar e nomear objetos presentes na cena ao redor da figurinha

---

## 3. Implementação Funcional

### Câmera
O aplicativo **IP Webcam** (Android) transmite o vídeo do celular via rede Wi-Fi local, conectando pelo endereço `http://[IP]:8080/video`. Isso permite usar a câmera de alta qualidade do smartphone sem necessidade de hardware adicional.

### Fluxo de identificação
1. O OpenCV captura o frame e detecta o retângulo da figurinha usando detecção de bordas (algoritmo Canny) e análise de contornos
2. O sistema tenta primeiro identificar o brasão da seleção via **ORB feature matching** — compara pontos-chave do recorte com 15 fotos de referência salvas localmente
3. Se não for brasão, o **EasyOCR** extrai o texto da faixa inferior da figurinha (onde ficam nome e clube)
4. O texto extraído é comparado com o banco de dados usando **RapidFuzz** (correspondência fuzzy), com pesos: 65% nome, 20% país, 15% clube
5. Se a confiança for >= 65/100, a figurinha é identificada e exibida na interface

### Banco de dados
SQLite com **300 figurinhas** (15 seleções × 20 figurinhas cada), incluindo brasão, figurinha especial "We Are [País]" e jogadores. Cada registro armazena código, nome, país, sigla, clube, posição, idade, altura e quantidade coletada.

### Interface
Desenvolvida em Tkinter com tema escuro. Exibe o feed da câmera ao vivo com anotações visuais, painel lateral com todas as informações da figurinha identificada, nível de confiança da identificação, status (figurinha nova ou repetida) e botão para registrar no banco.

### Otimizações de performance
Para garantir fluidez, YOLO e OCR rodam em **threads separadas** — a câmera nunca trava durante o processamento. O buffer da câmera é limitado a 1 frame, eliminando o atraso acumulado pelo Wi-Fi.

---

## 4. Código-Fonte

O código está organizado em módulos com responsabilidades separadas:

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | Ponto de entrada, inicializa banco e abre a interface |
| `config.py` | Parâmetros globais (limiares, intervalos, modelo YOLO) |
| `database/models.py` | Modelo ORM da tabela de figurinhas |
| `database/db.py` | Conexão SQLite e funções de consulta/atualização |
| `database/seed_data.py` | Dados das 300 figurinhas extraídos do álbum |
| `vision/preprocessor.py` | Melhoria de imagem e detecção do retângulo |
| `vision/detector.py` | Detecção de objetos com YOLOv8n |
| `vision/ocr_engine.py` | Motor EasyOCR |
| `vision/brasao_detector.py` | Identificação de brasões por ORB |
| `matching/matcher.py` | Correspondência fuzzy texto -> banco |
| `ui/app.py` | Interface gráfica completa |

---

## 5. Documentação Técnica

### Tecnologias Utilizadas

| Tecnologia | Descrição |
|---|---|
| **Python 3.13** | Linguagem principal, ambiente virtual (venv) |
| **OpenCV** | Processamento de imagem, detecção de retângulos, ORB feature matching |
| **YOLOv8n** | Ultralytics — detecção de objetos cotidianos (pré-treinado no COCO) |
| **EasyOCR** | Extração de texto das figurinhas (idiomas: pt, es, en, fr) |
| **RapidFuzz** | Correspondência fuzzy entre texto extraído e banco de dados |
| **SQLAlchemy + SQLite** | ORM e banco de dados local persistente |
| **Tkinter** | Interface gráfica em tempo real |
| **IP Webcam** | Aplicativo Android que transforma o celular em câmera via Wi-Fi |
| **Threading** | Execução paralela para não travar a câmera durante processamento |
| **Pillow** | Conversão de frames OpenCV para exibição no Tkinter |

### Estrutura de arquivos

```
catalogador_figurinhas/
├── main.py
├── config.py
├── database/
│   ├── models.py
│   ├── db.py
│   ├── seed_data.py
│   └── seed.py
├── vision/
│   ├── preprocessor.py
│   ├── detector.py
│   ├── ocr_engine.py
│   └── brasao_detector.py
├── matching/
│   └── matcher.py
├── ui/
│   └── app.py
└── brasoes/
    └── (15 fotos de referência dos brasões)
```

### Níveis de confiança da identificação

| Nível | Score | Descrição |
|---|---|---|
| Alta | >= 82/100 | Identificação segura |
| Média | >= 65/100 | Identificação com boa probabilidade |
| Não catalogada | < 65/100 | OCR leu texto mas sem correspondência no banco |

---

## 6. Critérios de Avaliação — Como o Projeto se Enquadra

| Critério | Como o projeto atende |
|---|---|
| **Funcionamento** | Sistema funcional em tempo real: identifica jogadores e brasões ao vivo pela câmera |
| **Criatividade** | Combina 3 técnicas de IA diferentes para resolver um problema do cotidiano |
| **Aplicação dos conceitos** | YOLOv8 (deep learning), EasyOCR (visão computacional), ORB (feature matching), RapidFuzz (NLP), SQLAlchemy (persistência) |
| **Organização do código** | Módulos separados por responsabilidade, tipagem estática, sem duplicação |
| **Apresentação** | Demonstração ao vivo com câmera do celular identificando figurinhas reais |
