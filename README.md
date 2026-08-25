# Gerador de Agendas e Calendários Personalizados

Sistema em Python para geração automatizada de agendas e calendários personalizados a partir de templates PDF.

O projeto calcula automaticamente os dados de calendário de um determinado ano — como dias da semana, feriados, Páscoa e Carnaval — e utiliza essas informações para preencher templates em PDF, mantendo o design original intacto.

A ideia é separar o design do template da lógica de datas, permitindo reutilizar o mesmo modelo todos os anos sem alterações manuais.

## 🚀 Funcionalidades

- Cálculo automático dos dias do ano.
- Identificação dos dias da semana.
- Cálculo de feriados nacionais fixos.
- Cálculo de datas móveis, como:
  - Páscoa
  - Carnaval
  - Sexta-feira Santa
  - Corpus Christi
- Geração automática do **próximo ano** (ano atual + 1).
- Suporte a dois tipos de produto:
  - **Agenda** (um mês por página).
  - **Calendário** (vários meses por página, ex.: calendário de parede).
- Preparação dos dados para aplicação em templates PDF.
- Geração de PDFs personalizados a partir de templates.
- Suporte a fontes customizadas (TTF/OTF).
- Ferramenta interativa para seleção de coordenadas (coordinate picker).
- Testes automatizados para garantir o funcionamento do sistema.

## 📦 Instalação

Clone o repositório e acesse a pasta do projeto:

git clone <URL_DO_REPOSITORIO>
cd agenda-generator

Instale as dependências:

pip install -r requirements.txt

## ▶️ Uso

### Geração de agenda (próximo ano automaticamente)

Para gerar uma agenda para o **próximo ano** (ex.: se estivermos em 2026, gera 2027):

python main.py --produto agenda --template templates/modelo_agenda.pdf

O resultado será salvo em `output/agenda_2027.pdf`.

### Geração de calendário (ex.: calendário de parede)

Para gerar um calendário com vários meses por página:

python main.py --produto calendario --template templates/modelo_calendario.pdf --layout config/layout_calendario_parede.json

O resultado será salvo em `output/calendario_2027.pdf`.

### Especificar um ano manualmente

Adicione `--ano`:

python main.py --produto agenda --ano 2028 --template templates/modelo_agenda.pdf

### Opções adicionais

- `--layout` : caminho do arquivo de layout JSON. Se omitido, usa o padrão do produto:
  - Agenda: `config/layout_agenda_diaria.json`
  - Calendário: `config/layout_calendario_parede.json`
- `--output` : caminho de saída personalizado.
- `--feriados-opcionais` : arquivos JSON adicionais de feriados estaduais/municipais.

Exemplo completo com feriados opcionais:

python main.py --produto agenda --ano 2028 --template templates/modelo.pdf --layout config/layout_agenda_diaria.json --output output/agenda_2028.pdf --feriados-opcionais config/feriados_estaduais.json

### Cálculo de datas (teste isolado)

Para executar o mecanismo de cálculo de datas para o próximo ano automaticamente:

python dates_engine.py

Ou especifique um ano:

python dates_engine.py 2027

## 🧪 Testes

Para executar todos os testes automatizados:

pytest

## 📁 Estrutura do projeto

agenda-generator/
├── main.py
│   └── Ponto de entrada principal (CLI)
├── dates_engine.py
│   └── Cálculo de datas, feriados e dias úteis
├── pdf_overlay.py
│   └── Overlay dos números no template PDF
├── generate_test_template.py
│   └── Gera PDFs de teste (agenda e calendário)
├── tools/
│   └── coordinate_picker.py
│       └── Ferramenta interativa de seleção de coordenadas
├── config/
│   ├── feriados.json
│   ├── layout_agenda_diaria.json
│   └── layout_calendario_parede.json
├── templates/
│   └── Templates PDF (oficiais e de teste)
├── output/
│   └── PDFs finais gerados
├── tests/
│   ├── test_dates_engine.py
│   ├── test_pdf_overlay.py
│   └── test_coordinate_picker.py
├── requirements.txt
└── README.md

## ⚙️ Como funciona

O projeto separa os **dados** (datas, feriados) do **design** (template PDF). O motor de datas calcula tudo e o módulo de overlay desenha os números nas posições definidas pelo layout.

Ano informado (ou próximo ano automático)
        │
        ▼
Motor de datas
        │
        ├── Dias
        ├── Dias da semana
        ├── Feriados fixos e móveis
        └── Dia útil
        │
        ▼
Template + Layout (coordenadas)
        │
        ▼
PDF personalizado

Assim, o mesmo template pode ser reutilizado todos os anos.

## 🎨 Templates

Os templates devem ser colocados na pasta `templates/`.

Você pode gerar templates de teste para validar o mecanismo de overlay:

### Template de agenda (12 páginas, grade 7x6 numerada)

python generate_test_template.py --mode agenda --out templates/template_teste_grade.pdf

### Template de calendário de parede (12 meses em uma página, 3x4)

python generate_test_template.py --mode calendario --out templates/template_calendario_parede.pdf --layout-out config/layout_calendario_parede.json

O argumento `--layout-out` gera automaticamente um layout JSON compatível com o template de teste.

## 🧭 Configuração de layout

O arquivo de layout (ex.: `config/layout_agenda_diaria.json`) define onde os números serão desenhados.

### Coordenadas

As coordenadas podem ser fornecidas em:

- **Pontos PDF** (origem inferior esquerda) — padrão.
- **Milímetros com origem superior esquerda** (comum no Canva/Illustrator), adicionando os campos:

"unidade": "mm",
"origem": "superior_esquerda",
"altura_pagina_mm": 297

Exemplo de célula (medida em mm a partir do topo esquerdo):

{"x": 10, "y": 15}

O sistema converte automaticamente para pontos PDF.

### Múltiplos meses por página (`months_per_page` e `slots`)

Para produtos como calendário de parede, use o campo `months_per_page`. Quando maior que 1, é necessário fornecer `slots`, uma lista com exatamente `months_per_page` itens.

Cada slot possui:

- `offset_x` e `offset_y` (deslocamento do slot na página).
- Opcionalmente, um `grid` próprio (6 linhas x 7 colunas). Se omitido, usa o `grid` global.

Exemplo para 12 meses em uma página:

{
  "week_start": "sunday",
  "months_per_page": 12,
  "unidade": "pt",
  "origem": "inferior_esquerda",
  "font": "Helvetica",
  "font_size": 12,
  "text_color": [0, 0, 0],
  "slots": [
    {
      "offset_x": 50,
      "offset_y": 690,
      "grid": [ ... ]
    },
    ...
  ]
}

### Fonte customizada

O layout pode incluir um campo opcional `font_file` com o caminho de um arquivo `.ttf` ou `.otf`. Se presente, a fonte será registrada e usada para desenhar os números. Exemplo:

"font_file": "fonts/MinhaFonte.ttf"

Se o arquivo não existir ou não puder ser carregado, o programa acusará um erro claro. Sem esse campo, a fonte padrão Helvetica é utilizada.

## 🖱️ Ferramenta de seleção de coordenadas

Para evitar medições manuais, use o `tools/coordinate_picker.py`. Ele abre o PDF, renderiza a página como imagem e permite clicar em dois pontos: centro da célula superior esquerda e centro da célula inferior direita. A partir deles, interpola automaticamente as 42 células.

Uso:

python tools/coordinate_picker.py templates/template_teste_grade.pdf --pagina 0 --output config/layout_gerado.json

Após clicar nos dois pontos, o script gera um arquivo JSON no formato esperado pelo sistema. Revise e renomeie se necessário.

## ⚙️ Configuração de feriados

Os feriados nacionais fixos são mantidos no arquivo `config/feriados.json`.

Feriados estaduais ou municipais podem ser adicionados em arquivos separados e passados pela opção `--feriados-opcionais`.

## 🛠️ Tecnologias

- Python 3
- Pytest
- pypdf e reportlab (manipulação de PDF)
- PyMuPDF (renderização para coordenadas)
- matplotlib (interface de seleção de pontos)
- JSON para configurações

## 📌 Objetivo do projeto

Automatizar a criação anual de agendas e calendários personalizados, eliminando o trabalho repetitivo de atualizar manualmente as datas enquanto mantém o design original dos produtos.

Futuramente, poderá receber uma interface gráfica ou web para facilitar a utilização por pessoas que não precisam interagir diretamente com o código.