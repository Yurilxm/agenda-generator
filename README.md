# Gerador de Agendas Personalizadas

Sistema em Python para geração automatizada de agendas e calendários personalizados.

O projeto calcula automaticamente os dados de calendário de um determinado ano — como dias da semana, feriados, Páscoa e Carnaval — e utiliza essas informações para preencher templates em PDF.

A ideia é manter o design da agenda separado da lógica de datas, permitindo reutilizar o mesmo modelo todos os anos sem precisar alterar manualmente as datas.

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
- Preparação dos dados para aplicação em templates PDF.
- Geração de PDFs personalizados a partir de templates.
- Testes automatizados para garantir o funcionamento do sistema.

## 📦 Instalação

Clone o repositório e acesse a pasta do projeto:

    git clone <URL_DO_REPOSITORIO>
    cd agenda-generator

Instale as dependências:

    pip install -r requirements.txt

## ▶️ Uso

### Geração de agenda completa (próximo ano automaticamente)

Para gerar uma agenda para o **próximo ano automaticamente** (ex.: se estivermos em 2026, gera 2027):

    python main.py --template templates/modelo.pdf

O resultado será salvo em `output/agenda_2027.pdf`.

### Especificar um ano manualmente

    python main.py --ano 2028 --template templates/modelo.pdf

O resultado será salvo em `output/agenda_2028.pdf`.

### Opções adicionais

- `--layout` : caminho do arquivo de layout JSON (padrão: `config/layout_agenda_diaria.json`)
- `--output` : caminho de saída personalizado
- `--feriados-opcionais` : arquivos JSON adicionais de feriados estaduais/municipais

Exemplo completo:

    python main.py --ano 2028 --template templates/modelo.pdf --layout config/layout_agenda_diaria.json --output output/agenda_2028.pdf --feriados-opcionais config/feriados_estaduais.json

### Cálculo de datas (teste isolado)

Para executar o mecanismo de cálculo de datas para o próximo ano automaticamente:

    python dates_engine.py

Ou especifique um ano:

    python dates_engine.py 2027

## 🧪 Testes

Para executar os testes automatizados do projeto:

    pytest

Todos os testes devem passar.

## 📁 Estrutura do projeto

    agenda-generator/
    │
    ├── main.py
    │   └── Ponto de entrada principal (CLI)
    │
    ├── dates_engine.py
    │   └── Motor responsável pelo cálculo de datas,
    │       dias da semana e datas especiais.
    │
    ├── pdf_overlay.py
    │   └── Módulo de overlay que desenha os números no template.
    │
    ├── generate_test_template.py
    │   └── Script para gerar um template de teste com grade numerada.
    │
    ├── config/
    │   ├── feriados.json
    │   └── layout_agenda_diaria.json
    │       └── Coordenadas das células do template.
    │
    ├── templates/
    │   └── Templates PDF utilizados como base.
    │
    ├── output/
    │   └── PDFs finais gerados pelo sistema.
    │
    ├── tests/
    │   └── Testes automatizados do projeto.
    │
    ├── requirements.txt
    └── README.md

## ⚙️ Como funciona

O funcionamento do projeto é baseado na separação entre dados e design.

    Ano informado (ou próximo ano automático)
          │
          ▼
    Motor de datas
          │
          ├── Dias
          ├── Dias da semana
          ├── Feriados
          ├── Páscoa
          ├── Carnaval
          ├── Sexta-feira Santa
          └── Corpus Christi
          │
          ▼
    Template da agenda
          │
          ▼
    PDF personalizado

Dessa forma, o mesmo template pode ser reutilizado em diferentes anos.

Por exemplo:

    Agenda 2027
         ↓
    Template + dados de 2027
         ↓
    agenda_2027.pdf

    Agenda 2028
         ↓
    Mesmo template + dados de 2028
         ↓
    agenda_2028.pdf

O objetivo é evitar alterações manuais nas datas a cada novo ano.

## 🎨 Templates

Os arquivos de template devem ser colocados na pasta:

    templates/

O design do template permanece separado da lógica responsável pelo cálculo das datas.

Isso permite que novos modelos de agenda ou calendário sejam adicionados sem precisar alterar o mecanismo principal de cálculo.

## ⚙️ Configuração de layout

O arquivo `config/layout_agenda_diaria.json` define onde os números serão desenhados. Você pode fornecer as coordenadas em **pontos PDF** diretamente (padrão) ou em **milímetros com origem no canto superior esquerdo** (comum no Canva/Illustrator).

Para usar milímetros e origem superior, inclua os campos:

    "unidade": "mm",
    "origem": "superior_esquerda",
    "altura_pagina_mm": 297

Exemplo de célula (medida em mm a partir do topo esquerdo):

    {"x": 10, "y": 15}

O script converterá automaticamente para pontos PDF (origem inferior esquerda).

### Fonte customizada

O layout pode incluir um campo opcional `"font_file"` com o caminho de um arquivo `.ttf` ou `.otf`. Se presente, a fonte será registrada e usada para desenhar os números. Exemplo:

    "font_file": "fonts/MinhaFonte.ttf"

Se o arquivo não existir ou não puder ser carregado, o programa acusará um erro claro. Sem esse campo, a fonte padrão Helvetica é utilizada.

Além disso, atualize a lista de funcionalidades para incluir "Suporte a fonte customizada (TTF/OTF)".

## ⚙️ Configuração de feriados

Os feriados nacionais fixos são mantidos no arquivo:

    config/feriados.json

Novos feriados ou datas especiais podem ser adicionados à configuração conforme a necessidade do projeto.

Feriados estaduais ou municipais podem ser adicionados em arquivos separados e passados pela opção `--feriados-opcionais`.

## 🛠️ Tecnologias

- Python
- Pytest
- Geração e manipulação de PDF (pypdf, reportlab)
- JSON para configurações
- Templates reutilizáveis

## 📌 Objetivo do projeto

Automatizar a criação anual de agendas e calendários personalizados, eliminando o trabalho repetitivo de atualizar manualmente as datas enquanto mantém o design original dos produtos.

O projeto poderá futuramente receber uma interface gráfica ou web para facilitar a utilização por pessoas que não precisam interagir diretamente com o código.