# 🤖 MCP LangChain Integration

**Model Context Protocol (MCP) com LangChain e Ollama - Agente Conversacional com Ferramentas Modulares**

Uma implementação completa que integra o Model Context Protocol (MCP) com LangChain e Ollama, criando um agente conversacional inteligente com memória e ferramentas externas modulares.

## 📋 Índice

- [Características](#-características)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Pré-requisitos](#-pré-requisitos)
- [Instalação](#-instalação)
- [Como Usar](#-como-usar)
- [Ferramentas Disponíveis](#-ferramentas-disponíveis)
- [Adicionando Novas Ferramentas](#-adicionando-novas-ferramentas)
- [Exemplos de Uso](#-exemplos-de-uso)
- [Arquitetura](#-arquitetura)
- [Troubleshooting](#-troubleshooting)
- [Contribuição](#-contribuição)

## ✨ Características

- 🧠 **Agente Conversacional Inteligente** com memória de contexto
- 🔧 **Ferramentas Modulares** descobertas automaticamente
- 🌐 **Protocolo MCP** para comunicação cliente-servidor
- 🤖 **Integração LangChain** para processamento avançado de linguagem
- 🦙 **Suporte Ollama** para modelos locais (DeepSeek-R1, Phi-3, Llama, etc.)
- 💬 **Memória de Conversa** para interações contextuais
- 🔄 **Arquitetura Extensível** - adicione ferramentas sem modificar o código principal
- 🛡️ **Tratamento Robusto de Erros** com fallbacks automáticos

## 🗂️ Estrutura do Projeto

```
mcp-langchain-integration/
├── mcp_client.py          # Cliente MCP com integração LangChain
├── mcp_server.py          # Servidor MCP com descoberta automática
├── tools/                 # Pacote de ferramentas modulares
│   ├── __init__.py        # Inicializador do pacote
│   ├── base_tool.py       # Classe base para todas as ferramentas
│   ├── get_weather.py     # Ferramenta de informações meteorológicas
│   ├── calculate.py       # Ferramenta de cálculos matemáticos
│   ├── get_current_time.py # Ferramenta de data/hora atual
│   └── random_number.py   # Ferramenta de números aleatórios
├── requirements.txt       # Dependências do projeto
└── README.md             # Este arquivo
```

## 🔧 Pré-requisitos

- **Python 3.9+**
- **Ollama** instalado e rodando
- **Modelo LLM** baixado (ex: `ollama pull deepseek-r1:14b`)

### Modelos Recomendados

```bash
# DeepSeek R1 (recomendado para raciocínio)
ollama pull deepseek-r1:14b

# Alternativas
ollama pull phi3:14b
ollama pull llama3.1:8b
ollama pull qwen2.5:14b
```

## 🚀 Instalação

1. **Clone ou baixe o projeto**
   ```bash
   git clone <seu-repositorio>
   cd mcp-langchain-integration
   ```

2. **Crie um ambiente virtual**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # ou
   venv\Scripts\activate     # Windows
   ```

3. **Instale as dependências**
   ```bash
   pip install -r requirements.txt
   ```

4. **Verifique se o Ollama está rodando**
   ```bash
   ollama serve
   ```

## 🎯 Como Usar

### Modo Básico (Cliente Integrado)

Execute o cliente que já inclui o servidor automaticamente:

```bash
python mcp_client.py
```

### Modo Avançado (Servidor Separado)

Para development ou debugging, execute servidor e cliente separadamente:

**Terminal 1 - Servidor:**
```bash
python mcp_server.py
```

**Terminal 2 - Cliente:**
```bash
python mcp_client.py
```

### Interface de Chat

```
🚀 Iniciando assistente conversacional...
✅ Assistente pronto! Digite 'sair' para encerrar.
💡 Comandos especiais: 'memoria' (ver histórico), 'limpar' (limpar memória)

👤 Você: Olá, como vai?
🤖 Assistente: Olá! Estou bem, obrigado. Como posso ajudá-lo hoje?

👤 Você: Qual o clima em Paris?
🤖 Assistente: Em Paris, está ensolarado com uma temperatura de 25°C e umidade de 60%.

👤 Você: Onde eu perguntei sobre o clima?
🤖 Assistente: Você perguntou sobre o clima em Paris.
```

## 🛠️ Ferramentas Disponíveis

### 1. **get_weather**
Obtenha informações meteorológicas para qualquer cidade.
```json
{
  "city": "São Paulo"
}
```

### 2. **calculate**
Realize cálculos matemáticos complexos.
```json
{
  "expression": "sqrt(16) + 2^3"
}
```

### 3. **get_current_time**
Obtenha data e hora atual do sistema.
```json
{}
```

### 4. **random_number**
Gere números aleatórios em intervalos específicos.
```json
{
  "min": 1,
  "max": 100
}
```

## ➕ Adicionando Novas Ferramentas

Criar uma nova ferramenta é simples! Siga estes passos:

### 1. Crie um novo arquivo em `tools/`

**Exemplo: `tools/translate_text.py`**

```python
from .base_tool import BaseTool
from typing import Dict, Any
import json

class TranslateTextTool(BaseTool):
    """
    Ferramenta para tradução de texto.
    """
    
    @property
    def name(self) -> str:
        return "translate_text"
    
    @property
    def description(self) -> str:
        return "Traduz texto entre diferentes idiomas"
    
    @property
    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Texto a ser traduzido"
                },
                "target_language": {
                    "type": "string",
                    "description": "Idioma de destino (ex: 'en', 'pt', 'es')"
                }
            },
            "required": ["text", "target_language"]
        }
    
    def execute(self, arguments: Dict[str, Any]) -> str:
        """
        Executa a tradução (implementação simplificada).
        """
        if not self.validate_arguments(arguments):
            return json.dumps({"error": "Argumentos inválidos"})
        
        text = arguments.get("text", "")
        target_lang = arguments.get("target_language", "en")
        
        # Aqui você integraria com uma API de tradução real
        # Por exemplo: Google Translate, DeepL, etc.
        
        result = {
            "original_text": text,
            "translated_text": f"[Traduzido para {target_lang}] {text}",
            "target_language": target_lang,
            "status": "success"
        }
        
        return json.dumps(result, indent=2, ensure_ascii=False)

# IMPORTANTE: Instância global para descoberta automática
tool_instance = TranslateTextTool()
```

### 2. Reinicie o servidor

A nova ferramenta será descoberta automaticamente na próxima execução!

```bash
python mcp_client.py
# A ferramenta "translate_text" agora estará disponível
```

## 💡 Exemplos de Uso

### Conversa com Memória

```
👤 Você: Qual o clima em Londres?
🤖 Assistente: Em Londres, está nublado com 18°C e umidade de 75%.

👤 Você: E quanto é 15 * 30?
🤖 Assistente: O resultado de 15 * 30 é 450.

👤 Você: Onde perguntei sobre clima e qual foi o último cálculo?
🤖 Assistente: Você perguntou sobre o clima em Londres, e o último cálculo que fez foi 15 * 30, que resultou em 450.
```

### Comandos Especiais

```bash
# Ver histórico da conversa
👤 Você: memoria

# Limpar histórico
👤 Você: limpar

# Sair do programa
👤 Você: sair
```

## 🏗️ Arquitetura

### Componentes Principais

1. **MCP Server** (`mcp_server.py`)
   - Descobre ferramentas automaticamente
   - Processa requisições JSON-RPC
   - Gerencia recursos e capacidades

2. **MCP Client** (`mcp_client.py`)
   - Interface com LangChain
   - Gerencia memória de conversa
   - Processa entrada do usuário

3. **Ferramentas Modulares** (`tools/`)
   - Herdam de `BaseTool`
   - Descobertas automaticamente
   - Validação automática de parâmetros

### Fluxo de Dados

```
Usuário → Cliente → Agente LangChain → Ferramenta MCP → Servidor MCP → Resultado → Usuário
```

### Protocolo de Comunicação

O projeto usa JSON-RPC 2.0 para comunicação entre cliente e servidor:

```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "method": "tools/call",
  "params": {
    "name": "get_weather",
    "arguments": {"city": "Rio de Janeiro"}
  }
}
```

## 🔍 Troubleshooting

### Problemas Comuns

#### 1. **Erro: "Cannot run the event loop while another loop is running"**
```bash
pip install nest-asyncio
```
O código já inclui `nest_asyncio.apply()` para resolver isso.

#### 2. **Erro: "Expecting value: line 1 column 1 (char 0)"**
- Verifique se o servidor MCP está rodando
- Verifique se há erros no stderr do servidor
- Certifique-se de que o diretório `tools/` existe

#### 3. **Ferramenta não descoberta**
- Verifique se o arquivo da ferramenta está em `tools/`
- Certifique-se de ter `tool_instance = SuaClasse()` no final do arquivo
- Verifique se herda de `BaseTool`

#### 4. **Modelo Ollama não responde**
```bash
# Verifique se o Ollama está rodando
ollama serve

# Verifique se o modelo está disponível
ollama list

# Baixe o modelo se necessário
ollama pull deepseek-r1:14b
```

### Debug Mode

Para debug detalhado, verifique os logs no stderr:

```bash
python mcp_server.py 2> debug.log
```

## 📦 Dependências

```txt
langchain>=0.1.0
langchain-ollama>=0.1.0
nest-asyncio>=1.5.0
pydantic>=2.0.0
```

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/nova-ferramenta`)
3. Commit suas mudanças (`git commit -am 'Adiciona nova ferramenta'`)
4. Push para a branch (`git push origin feature/nova-ferramenta`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.

## 🙏 Agradecimentos

- **LangChain** pela framework de agentes
- **Ollama** pelos modelos locais
- **Model Context Protocol (MCP)** pela especificação
- **DeepSeek** pelo excelente modelo R1

---

**Desenvolvido por Ricardo Martin** 🚀

*"Construindo o futuro da IA conversacional, uma ferramenta por vez."*