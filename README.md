# Gerador de Agendas e Calendários Personalizados

Sistema em Python para geração automatizada de agendas e calendários personalizados a partir de templates PDF.

O projeto calcula automaticamente os dados de calendário de um determinado ano — como dias da semana, feriados, Páscoa e Carnaval — e utiliza essas informações para preencher templates em PDF, mantendo o design original intacto.

A ideia é separar o design do template da lógica de datas, permitindo reutilizar o mesmo modelo todos os anos sem alterações manuais.

## 🚀 Funcionalidades

* Cálculo automático dos dias do ano.
* Identificação dos dias da semana.
* Cálculo de feriados nacionais fixos.
* Cálculo de datas móveis, como:
  * Páscoa
  * Carnaval
  * Sexta-feira Santa
  * Corpus Christi
* Geração automática do **próximo ano** (ano atual + 1).
* Suporte a múltiplos produtos:
  * **Agenda mensal** (um mês por página).
  * **Agenda diária** (um dia por página).
  * **Agenda semanal irregular** (padrão 2, 2, 1, 2 dias por página).
  * **Calendário de parede** (vários meses por página).
  * **Visualização semanal alinhada** (`align_to_monday`) — novo na v2.0!
* Preparação dos dados para aplicação em templates PDF.
* Geração de PDFs personalizados a partir de templates.
* Suporte a fontes customizadas (TTF/OTF).
* Ferramenta interativa para seleção de coordenadas (coordinate picker) com GUI.
* Interface gráfica simples com Tkinter e **temas configuráveis** — novo na v2.0!
* Testes automatizados para garantir o funcionamento do sistema (54 testes).
* **Validação de tamanho de página do template** — novo na v2.0!
* **Feriados estaduais/municipais de exemplo** — novo na v2.0!

## 📦 Instalação

Clone o repositório e acesse a pasta do projeto:

```bash
git clone https://github.com/Yurilxm/agenda-generator.git
cd agenda-generator
```

### Ambiente virtual

É recomendado utilizar um ambiente virtual para manter as dependências do projeto isoladas do restante do sistema.

No Windows:

```bash
python -m venv venv
```

Ative o ambiente virtual:

```bash
.\venv\Scripts\activate
```

Instale as dependências essenciais de produção:

```bash
pip install -r requirements.txt
```

Se você for desenvolver ou executar os testes, instale também as dependências de desenvolvimento:

```bash
pip install -r requirements-dev.txt
```

## ▶️ Uso

### Geração de agenda mensal

Por padrão, o sistema gera automaticamente o **próximo ano**.

Exemplo: se o ano atual for 2026, será gerada a agenda de 2027.

```bash
python main.py --produto agenda --template templates/modelo_agenda.pdf
```

O resultado será salvo em:

```text
output/agenda_2027.pdf
```

### Geração de calendário de parede

Para gerar um calendário com vários meses por página:

```bash
python main.py --produto calendario --template templates/modelo_calendario.pdf --layout config/layout_calendario_parede.json
```

O resultado será salvo em:

```text
output/calendario_2027.pdf
```

### Visualização semanal (align_to_monday)

Para gerar agenda com semanas alinhadas (segunda a domingo), use um layout com `"align_to_monday": true` e `"unidade_iteracao": "dia"`:

```json
{
  "unidade_iteracao": "dia",
  "align_to_monday": true,
  "page_pattern": [1],
  "slots": [{
    "offset_x": 0,
    "offset_y": 0,
    "grid": [[{"x": 50, "y": 600} for _ in range(7)]]
  }]
}
```

Isso agrupará os dias em semanas (segunda a domingo) e usará uma semana por slot/página.

### Especificar um ano manualmente

Adicione a opção `--ano`:

```bash
python main.py --produto agenda --ano 2028 --template templates/modelo_agenda.pdf
```

### Opções adicionais

* `--layout`: caminho do arquivo de layout JSON. Se omitido, utiliza o layout padrão do produto:
  * Agenda: `config/layout_agenda_diaria.json`
  * Calendário: `config/layout_calendario_parede.json`
* `--output`: caminho de saída personalizado.
* `--feriados-opcionais`: arquivos JSON adicionais contendo feriados estaduais ou municipais.
* `--version`: mostra a versão do programa.

Exemplo completo:

```bash
python main.py --produto agenda --ano 2028 --template templates/modelo.pdf --layout config/layout_agenda_diaria.json --output output/agenda_2028.pdf --feriados-opcionais config/feriados_estaduais_exemplo.json config/feriados_municipais_exemplo.json
```

### Cálculo de datas (teste isolado)

Para executar o mecanismo de cálculo de datas utilizando automaticamente o próximo ano:

```bash
python dates_engine.py
```

Ou especifique um ano:

```bash
python dates_engine.py 2027
```

## 🖥️ Interface gráfica

O projeto inclui uma interface gráfica simples utilizando **Tkinter**, biblioteca que já acompanha o Python no Windows, para facilitar o uso por pessoas que não querem utilizar o terminal.

Para executar:

```bash
python gui.py
```

Na janela, você pode:

* Selecionar o produto (`agenda` ou `calendario`).
* Escolher o template PDF.
* Escolher o layout JSON, opcionalmente.
* Definir o ano, utilizando o próximo ano automaticamente como padrão.
* Escolher o local de saída, utilizando a pasta `output/` como padrão.
* Clicar em **"Gerar PDF"**.

A interface gráfica utiliza as mesmas funções disponíveis na execução pelo terminal. Dessa forma, as opções de layout e os diferentes formatos de agenda e calendário continuam sendo suportados.

### Temas visuais (v2.0+)

A interface gráfica suporta temas configuráveis via `config/theme.json`. Você pode personalizar:

* Cores (gradiente de fundo, botões, textos, status)
* Dimensões (janela, card, padding)
* Fontes (títulos, labels, botões, status)
* Decorações (bolhas, ícones)

Exemplo de `config/theme.json`:

```json
{
  "name": "meu_tema",
  "colors": {
    "fundo": "#e8d5f5",
    "botao": "#ff85a1",
    "botao_hover": "#ff6b94",
    "status_ok": "#2e7d32",
    "status_erro": "#c62828"
  },
  "dimensions": {
    "window_width": 620,
    "window_height": 540
  },
  "fonts": {
    "title": ["Segoe UI", 16, "bold"],
    "button": ["Segoe UI", 12, "bold"]
  }
}
```

## 🧪 Testes

Para executar todos os testes automatizados:

```bash
pytest
```

Para executar com cobertura:

```bash
pytest --cov=.
```

Os testes cobrem:
- Motor de datas (feriados, dias úteis, anos bissextos)
- Overlay PDF (paginação, grids, campos, fontes)
- Coordinate picker (interpolação, conversão de coordenadas)
- Generalização (page_pattern, slots, unidades mm/superior_esquerda)
- **Integração end-to-end** (geração completa de PDFs, validação de template, CLI)

## 📁 Estrutura do projeto

```text
agenda-generator/
├── main.py                    # Ponto de entrada principal (CLI)
├── gui.py                     # Interface gráfica com temas
├── dates_engine.py            # Cálculo de datas, feriados e dias úteis
├── pdf_overlay.py             # Overlay dos números e campos no template PDF
├── generate_test_template.py  # Gera PDFs de teste (agenda e calendário)
├── tools/
│   └── coordinate_picker.py   # Ferramenta interativa de seleção de coordenadas
├── config/
│   ├── feriados.json                     # Feriados nacionais fixos
│   ├── feriados_estaduais_exemplo.json   # Exemplo feriados estaduais
│   ├── feriados_municipais_exemplo.json  # Exemplo feriados municipais
│   ├── layout_agenda_diaria.json         # Layout padrão agenda diária
│   ├── layout_calendario_parede.json     # Layout calendário de parede
│   └── theme.json                        # Tema visual da GUI
├── templates/
│   └── Templates PDF (oficiais e de teste)
├── output/
│   └── PDFs finais gerados
├── tests/
│   ├── test_dates_engine.py
│   ├── test_pdf_overlay.py
│   ├── test_coordinate_picker.py
│   ├── test_generalizacao.py
│   └── test_integration.py       # Testes end-to-end
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## ⚙️ Como funciona

O projeto separa os **dados** (datas e feriados) do **design** (template PDF).

O motor de datas calcula todas as informações necessárias e o módulo de overlay desenha os números e campos nas posições definidas pelo layout.

```text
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
Unidade de iteração
(mês, dia ou semana)
        │
        ▼
Page Pattern
(distribuição das unidades por página)
        │
        ▼
Template + Layout
(coordenadas e campos)
        │
        ▼
PDF personalizado
```

Assim, o mesmo template pode ser reutilizado todos os anos.

## 🎨 Templates

Os templates devem ser colocados na pasta `templates/`.

É possível gerar templates de teste para validar o mecanismo de overlay.

### Template de agenda

Gera um template de agenda com 12 páginas e uma grade 7x6 numerada:

```bash
python generate_test_template.py --mode agenda --out templates/template_teste_grade.pdf
```

### Template de calendário de parede

Gera um template de calendário com 12 meses em uma página, organizados em uma grade 3x4:

```bash
python generate_test_template.py --mode calendario --out templates/template_calendario_parede.pdf --layout-out config/layout_calendario_parede.json
```

O argumento `--layout-out` gera automaticamente um arquivo JSON de layout compatível com o template de teste.

## 🧭 Configuração de layout

O arquivo de layout, como `config/layout_agenda_diaria.json`, define onde os números e demais informações serão desenhados no PDF.

### Coordenadas

As coordenadas podem ser fornecidas em:

* **Pontos PDF**, utilizando a origem inferior esquerda — padrão.
* **Milímetros**, utilizando a origem superior esquerda — comum em ferramentas como Canva e Illustrator.

Para utilizar milímetros com origem superior esquerda, adicione:

```json
"unidade_coordenadas": "mm",
"origem": "superior_esquerda",
"altura_pagina_mm": 297
```

Exemplo de uma célula medida em milímetros a partir do canto superior esquerdo:

```json
{
  "x": 10,
  "y": 15
}
```

O sistema converte automaticamente essas coordenadas para pontos PDF.

### Iteração e paginação (`unidade_iteracao` e `page_pattern`)

O sistema pode iterar por **mês**, por **dia** ou por **semana** (com `align_to_monday`).

Para definir isso, utilize `unidade_iteracao`:

* `"mes"`: cada unidade de processamento representa um mês.
* `"dia"`: cada unidade de processamento representa um dia do ano.
* `"semana"`: (interno) usado automaticamente quando `align_to_monday: true`.

A distribuição das unidades nas páginas é controlada por `page_pattern`, uma lista de inteiros que se repete ciclicamente.

Exemplos:

#### Agenda mensal

```json
"page_pattern": [1]
```

#### Calendário de parede

```json
"page_pattern": [12]
```

#### Agenda diária

```json
"page_pattern": [1],
"unidade_iteracao": "dia"
```

#### Agenda semanal irregular

```json
"page_pattern": [2, 2, 1, 2],
"unidade_iteracao": "dia"
```

O padrão `[2, 2, 1, 2]` permite distribuir os dias em páginas seguindo uma sequência de 2, 2, 1 e 2 dias, repetida conforme necessário.

#### Visualização semanal alinhada (v2.0+)

```json
"page_pattern": [1],
"unidade_iteracao": "dia",
"align_to_monday": true
```

O campo antigo `months_per_page` é mantido por compatibilidade. Internamente, ele equivale a um `page_pattern` contendo um único valor.

## 📐 Slots e campos

Cada página pode possuir um ou mais **slots**, correspondentes às unidades que serão posicionadas nela.

Cada slot pode possuir:

* `offset_x`: deslocamento horizontal do slot.
* `offset_y`: deslocamento vertical do slot.
* `grid`: grade 6x7 para desenhar os números de um mês.
* `campos`: lista de campos de texto para desenhar informações específicas.

Os campos são utilizados principalmente nos formatos de agenda diária e semanal irregular.

Cada campo em `campos` possui:

* `tipo`: tipo de informação calculada pelo `dates_engine.py`.
* `x`: posição horizontal relativa dentro do slot.
* `y`: posição vertical relativa dentro do slot.
* `font`: fonte utilizada, opcional.
* `font_size`: tamanho da fonte, opcional.
* `text_color`: cor do texto, opcional.

Os tipos de campo disponíveis são:

* `"dia"` — número do dia.
* `"dia_semana"` — nome do dia da semana.
* `"mes"` — nome do mês.
* `"ano"` — ano.
* `"feriado"` — nome do feriado, ficando vazio quando não houver feriado.

### Exemplo de slot para agenda diária

```json
{
  "unidade_iteracao": "dia",
  "page_pattern": [1],
  "slots": [
    {
      "offset_x": 0,
      "offset_y": 0,
      "campos": [
        {
          "tipo": "dia",
          "x": 100,
          "y": 500,
          "font_size": 40
        },
        {
          "tipo": "dia_semana",
          "x": 100,
          "y": 460,
          "font_size": 20
        },
        {
          "tipo": "mes",
          "x": 100,
          "y": 420,
          "font_size": 16
        }
      ]
    }
  ]
}
```

## 🔤 Fonte customizada

O layout pode incluir o campo opcional `font_file` apontando para um arquivo `.ttf` ou `.otf`.

Exemplo:

```json
"font_file": "fonts/MinhaFonte.ttf"
```

Se o arquivo existir e puder ser carregado, a fonte será registrada e utilizada para desenhar os textos.

Caso o arquivo não exista ou não possa ser carregado, o programa apresentará um erro claro.

Se `font_file` não for informado, será utilizada a fonte padrão Helvetica.

## 🖱️ Ferramenta de seleção de coordenadas

Para evitar medições manuais, utilize o `tools/coordinate_picker.py`.

A ferramenta abre o PDF, renderiza a página como imagem e permite clicar nos pontos necessários:

* **Modo `grade`**: clique no centro da célula superior esquerda e no centro da célula inferior direita → gera grade 7x6.
* **Modo `multi-grade`**: clique dois pontos por slot → gera múltiplos slots com grade.
* **Modo `campos`** (v2.0+): interface gráfica para selecionar tipo de campo e clicar na posição → gera layout com `campos`.

Uso:

```bash
# Modo grade (agenda mensal)
python tools/coordinate_picker.py templates/template_teste_grade.pdf --modo grade

# Modo multi-grade (calendário de parede)
python tools/coordinate_picker.py templates/template_teste_grade.pdf --modo multi-grade --slots 12

# Modo campos (agenda diária/semanal)
python tools/coordinate_picker.py templates/template_teste_grade.pdf --modo campos --campos 4
```

Após clicar nos pontos, o script gera um arquivo JSON no formato esperado pelo sistema.

Revise o arquivo gerado e renomeie-o ou mova-o para o local desejado, se necessário.

## ⚙️ Configuração de feriados

Os feriados nacionais fixos são mantidos no arquivo:

```text
config/feriados.json
```

Feriados estaduais ou municipais podem ser adicionados em arquivos JSON separados e passados ao programa utilizando a opção `--feriados-opcionais`.

Exemplo:

```bash
python main.py --produto agenda --ano 2028 --template templates/modelo.pdf --feriados-opcionais config/feriados_estaduais_exemplo.json config/feriados_municipais_exemplo.json
```

Arquivos de exemplo incluídos:
- `config/feriados_estaduais_exemplo.json` — feriados estaduais comuns (SP, RJ, RS, PR, SC, etc.)
- `config/feriados_municipais_exemplo.json` — feriados municipais comuns (aniversários de capitais, padroeiros)

## 🧪 Passo a passo para testar

### 1. Ative o ambiente virtual

No Windows:

```bash
.\venv\Scripts\activate
```

### 2. Execute a interface gráfica

```bash
python gui.py
```

### 3. Teste a geração de uma agenda

Na interface, utilize:

* **Produto:** `agenda`
* **Template:** `templates/template_teste_grade.pdf`
* **Layout:** deixe vazio para utilizar `config/layout_agenda_diaria.json`
* **Ano:** deixe vazio para utilizar automaticamente o próximo ano (`2027`)
* **Saída:** deixe vazio para utilizar a pasta `output/`

Clique em **"Gerar PDF"**.

### 4. Verifique o resultado

O arquivo deverá ser gerado em:

```text
output/agenda_2027.pdf
```

### 5. Teste o calendário

Repita o processo selecionando:

* **Produto:** `calendario`
* **Template:** `templates/template_calendario_parede.pdf`
* **Layout:** `config/layout_calendario_parede.json`
* **Ano:** deixe vazio para utilizar automaticamente o próximo ano.
* **Saída:** deixe vazio para utilizar a pasta `output/`.

Após clicar em **"Gerar PDF"**, verifique se o calendário foi gerado corretamente na pasta `output/`.

## 🛠️ Tecnologias

* Python 3.10+
* Tkinter (GUI nativa)
* Pytest (testes)
* pypdf (leitura/escrita PDF)
* ReportLab (geração PDF)
* PyMuPDF (renderização PDF para coordinate picker)
* Matplotlib (interface interativa coordinate picker)
* python-dateutil (cálculo de Páscoa)
* JSON (configurações)

As bibliotecas `pypdf` e `reportlab` são utilizadas para manipulação e geração de PDFs.

O `PyMuPDF` é utilizado para renderização e suporte à seleção de coordenadas.

O `matplotlib` é utilizado na interface interativa do coordinate picker.

O **Tkinter** é utilizado para a interface gráfica principal.

Os arquivos JSON são utilizados para armazenar configurações de feriados, layouts e temas.

## 📌 Objetivo do projeto

Automatizar a criação anual de agendas e calendários personalizados, eliminando o trabalho repetitivo de atualizar manualmente as datas enquanto mantém o design original dos produtos.

A arquitetura foi desenvolvida para separar a **lógica de geração**, os **dados de calendário** e o **design dos templates**, permitindo que novos modelos e formatos sejam adicionados sem a necessidade de alterar o mecanismo principal do sistema.

## 📋 Changelog

### v2.0.0 (2026-12-02)
- ✅ **align_to_monday**: Visualização semanal alinhada (segunda a domingo)
- ✅ **Temas GUI**: Configuração visual via `config/theme.json`
- ✅ **Validação de template**: Verifica tamanho consistente das páginas
- ✅ **Feriados de exemplo**: Arquivos estaduais/municipais em `config/`
- ✅ **Coordinate picker modo `campos`**: Interface gráfica em vez de `input()`
- ✅ **Type hints completos**: Funções internas tipadas
- ✅ **Encoding UTF-8**: Correção de acentuação no terminal Windows
- ✅ **Error handling GUI**: Separação erros de usuário vs desenvolvedor
- ✅ **Testes de integração**: 8 novos testes end-to-end
- ✅ **CLI melhorado**: `--version`, help detalhado com exemplos
- ✅ **Gradiente otimizado**: PhotoImage em vez de 540 linhas Canvas
- ✅ **Layout calendário gerado programaticamente**: `generate_test_template.py`
- ✅ **Limpeza do repo**: Removidos `build/`, `dist/`

### v1.0.0
- Versão inicial com suporte a agenda mensal, diária, semanal irregular e calendário de parede

## 🤝 Contribuindo

1. Faça um fork do projeto
2. Crie uma branch para sua feature (`git checkout -b feature/nova-funcionalidade`)
3. Commit suas mudanças (`git commit -am 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.