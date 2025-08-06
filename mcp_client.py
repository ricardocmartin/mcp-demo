import nest_asyncio
nest_asyncio.apply()  # DEVE ser chamado ANTES de qualquer import do LangChain

import asyncio
import json
import subprocess
import sys
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from langchain.tools import BaseTool
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain_ollama import OllamaLLM
from langchain.memory import ConversationBufferMemory
from pydantic import BaseModel, Field, validator
import uuid
import os
from mcp_server import MCPRequest, MCPResponse, MCPServer

@dataclass
class MCPClient:
    """Cliente MCP que se conecta ao servidor"""
    
    def __init__(self, server_path: str):
        self.server_path = server_path
        self.server_process = None
        self.initialized = False
        
    async def start_server(self):
        """Inicia o servidor MCP"""
        try:
            self.server_process = subprocess.Popen(
                [sys.executable, self.server_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=0
            )
            
            # Inicializa o servidor
            response = await self._send_request({
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "roots": {"listChanged": True},
                        "sampling": {}
                    },
                    "clientInfo": {
                        "name": "mcp-poc-client",
                        "version": "1.0.0"
                    }
                }
            })
            
            # Verificação corrigida de erro
            if response.get("error") is not None:
                raise RuntimeError(f"Erro na inicialização: {response['error']}")
            
            self.initialized = True
            print("✅ Servidor MCP iniciado e inicializado!")
            
        except Exception as e:
            print(f"❌ Erro ao iniciar servidor MCP: {e}")
            raise
    
    async def _send_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Envia requisição para o servidor MCP"""
        if not self.server_process:
            raise RuntimeError("Servidor MCP não foi iniciado")
        
        # Envia requisição
        request_json = json.dumps(request) + "\n"
        self.server_process.stdin.write(request_json)
        self.server_process.stdin.flush()
        
        # Lê resposta
        response_line = self.server_process.stdout.readline()
        if not response_line:
            raise RuntimeError("Nenhuma resposta do servidor MCP")
        
        return json.loads(response_line.strip())
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """Lista ferramentas disponíveis no servidor MCP"""
        if not self.initialized:
            await self.start_server()
        
        request = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tools/list"
        }
        
        response = await self._send_request(request)
        
        # Verificação corrigida de erro
        if response.get("error") is not None:
            raise RuntimeError(f"Erro ao listar ferramentas: {response['error']}")
        
        return response["result"]["tools"]
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Chama uma ferramenta no servidor MCP"""
        if not self.initialized:
            await self.start_server()
        
        # Garante que 'arguments' é um dicionário
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except Exception as e:
                raise ValueError(f"Argumentos devem ser um dicionário ou JSON válido: {e}")

        if not isinstance(arguments, dict):
            raise ValueError("Argumentos devem ser um dicionário.")

        request = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }

        try:
            response = await self._send_request(request)
        except Exception as e:
            raise RuntimeError(f"Erro ao enviar requisição para ferramenta {tool_name}: {e}")

        # Verificação corrigida de erro
        if response.get("error") is not None:
            raise RuntimeError(f"Erro ao chamar ferramenta {tool_name}: {response['error']}")
        
        # Extrai conteúdo da resposta com checagem de existência
        result = response.get("result", {})
        content = result.get("content", [])
        if isinstance(content, list) and len(content) > 0 and "text" in content[0]:
            return content[0]["text"]
        
        return "Sem resposta da ferramenta"
    
    def stop_server(self):
        """Para o servidor MCP"""
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()
            print("🛑 Servidor MCP parado")

class MCPToolInput(BaseModel):
    """Modelo de entrada para ferramentas MCP"""
    arguments: Dict[str, Any] = Field(description="Argumentos para a ferramenta")
    
    @validator('arguments', pre=True)
    def parse_json_string(cls, v):
        """Converte string JSON em dicionário"""
        if isinstance(v, str):
            try:
                # Limpa a string e tenta converter para JSON
                clean_str = v.strip()
                if clean_str.startswith('{') and clean_str.endswith('}'):
                    import json
                    return json.loads(clean_str)
            except:
                pass
        return v


class MCPTool(BaseTool):
    """Ferramenta LangChain que usa MCP"""
    name: str
    description: str
    mcp_client: MCPClient
    tool_name: str
    args_schema = MCPToolInput
    
    def _run(self, arguments: Dict[str, Any]) -> str:
        """Executa a ferramenta via MCP"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(
                self.mcp_client.call_tool(self.tool_name, arguments)
            )
        finally:
            loop.close()

class MCPAgent:
    """Agente que integra MCP com LangChain e Ollama"""
    
    def __init__(self, server_path: str, ollama_model: str = "deepseek-r1:14b"):
        self.mcp_client = MCPClient(server_path)
        
        # ✅ Configuração ESPECÍFICA para deepseek-r1
        self.llm = OllamaLLM(
            model=ollama_model,
            temperature=0.0,        # Zero criatividade para formato
            num_predict=400,        # Deepseek precisa de mais espaço
            top_p=0.7,              # Balanceado para deepseek
            top_k=30,               # Vocabulário focado
            repeat_penalty=1.2,     # Evita repetições
            num_ctx=3072,           # Deepseek funciona melhor com mais contexto
            num_thread=4            # Otimizado para 14b
        )

        self.tools = []
        self.agent = None
        self.agent_executor = None
    
    def _create_agent_with_memory(self):
        """
        Cria um agente com memória incluída no prompt.
        """
        # Template de prompt modificado para incluir histórico
        template = """
        Você é um assistente útil e conversacional que lembra de informações anteriores.

        Histórico da conversa:
        {chat_history}
        
        Você tem acesso às seguintes ferramentas:
        {tools}
        
        Use este formato para usar ferramentas:
        Thought: Preciso usar uma ferramenta para responder esta pergunta
        Action: nome_da_ferramenta  
        Action Input: {{"parametro": "valor"}}
        Observation: resultado_da_ferramenta
        Thought: Agora posso dar uma resposta baseada nas informações
        Final Answer: sua_resposta_conversacional
        
        Lembre-se sempre de informações mencionadas anteriormente na conversa.
        
        Pergunta: {input}
        {agent_scratchpad}
        """
        
        prompt = PromptTemplate(
            template=template,
            input_variables=["input", "chat_history", "agent_scratchpad", "tools"]
        )
        
        agent = create_react_agent(self.llm, self.tools, prompt)
        
        return AgentExecutor.from_agent_and_tools(
            agent=agent,
            tools=self.tools,
            memory=self.memory,  # CHAVE: Adiciona a memória aqui
            verbose=True,
            handle_parsing_errors=True,
            early_stopping_method="force"
        )
    
    async def setup(self):
        """Configura o agente com as ferramentas MCP"""
        print("🔧 Configurando agente MCP com ferramentas disponíveis...")
        
        # Inicia servidor MCP
        await self.mcp_client.start_server()
        
        # Lista ferramentas disponíveis
        mcp_tools = await self.mcp_client.list_tools()
        print(f"🔧 Ferramentas MCP encontradas: {len(mcp_tools)}")
        
        # Cria ferramentas LangChain
        for mcp_tool in mcp_tools:
            tool = MCPTool(
                name=mcp_tool["name"],
                description=mcp_tool["description"],
                mcp_client=self.mcp_client,
                tool_name=mcp_tool["name"]
            )
            self.tools.append(tool)
            print(f"  ✅ {mcp_tool['name']}: {mcp_tool['description']}")
        
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="output"
        )

        # Cria prompt personalizado - formato correto para LangChain ReAct
        prompt_template = """Responda perguntas em português usando ferramentas quando necessário.

Histórico da conversa:
{chat_history}

Ferramentas disponíveis:
{tools}

FORMATO OBRIGATÓRIO - siga EXATAMENTE:

Para usar ferramenta:
Question: {input}
Thought: [seu pensamento]
Action: [nome exato: {tool_names}]
Action Input: [JSON em uma linha]
Observation: [resultado]
Thought: [análise]
Final Answer: [resposta em português]

Para resposta direta:
Question: {input}
Thought: [seu pensamento]
Final Answer: [resposta em português]

EXEMPLOS EXATOS:

Exemplo 1 - Clima:
Question: Como está o tempo em Paris?
Thought: Preciso verificar o clima de Paris
Action: get_weather
Action Input: {{"city": "Paris"}}
Observation: resultado da ferramenta
Thought: Agora tenho as informações
Final Answer: Em Paris está...

Exemplo 2 - Cálculo:
Question: Quanto é 15 * 25?
Thought: Preciso calcular esta multiplicação
Action: calculate
Action Input: {{"expression": "15 * 25"}}
Observation: resultado da ferramenta
Thought: O resultado é claro
Final Answer: 15 * 25 = 375

Exemplo 3 - Resposta direta:
Question: Olá, como vai?
Thought: Esta é uma saudação, posso responder diretamente
Final Answer: Olá! Estou bem, obrigado. Como posso ajudá-lo?

REGRAS CRÍTICAS:
- Action: deve ser seguido do nome da ferramenta SEM formatação
- Action Input: deve ser JSON válido em UMA linha SEM markdown
- NÃO use **negrito**, ```código``` ou outros formatos
- NÃO quebre linhas no JSON

Question: {input}
Thought:{agent_scratchpad}"""

        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["input", "chat_history", "agent_scratchpad"],
            partial_variables={
                "tools": "\n".join([f"{tool.name}: {tool.description}" for tool in self.tools]),
                "tool_names": ", ".join([tool.name for tool in self.tools])
            }
        )

        # Cria agente
        self.agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            verbose=True,
            memory=self.memory,
            handle_parsing_errors=True,
            max_iterations=2,           # Deepseek pode precisar de 2 iterações
            early_stopping_method="force",  # Mais suave que "force"
            return_intermediate_steps=False
        )
        print("🤖 Agente MCP configurado com sucesso!")
    
    async def chat(self, message: str) -> str:
        if not self.agent_executor:
            await self.setup()
        
        try:
            response = self.agent_executor.invoke({"input": message})            
            return response["output"]
        except Exception as e:
            print(f"⚠️ Erro no agente: {str(e)}")

    
    def stop(self):
        """Para o agente e servidor MCP"""
        self.mcp_client.stop_server()

async def main():
    """Função principal para demonstração"""
    print("🚀 Iniciando POC do Model Context Protocol com LangChain e Ollama\n")
    
    # Verifica se o servidor MCP existe
    server_path = "mcp_server.py"
    if not os.path.exists(server_path):
        print(f"❌ Arquivo do servidor MCP não encontrado: {server_path}")
        print("Execute primeiro a criação do servidor MCP!")
        return
    
    # Cria agente MCP
    agent = MCPAgent(server_path)
    # agent = MCPAgent(server_path, "phi3")
    
    try:
        # Configura o agente
        await agent.setup()
        
        print("\n" + "="*60)
        print("🎯 POC MCP + LangChain + Ollama - Chat Interativo")
        print("Digite 'quit' para sair")
        print("="*60 + "\n")
        
        # Loop de chat interativo
        while True:
            try:
                user_input = input("Você: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'sair']:
                    break
                
                if not user_input:
                    continue
                
                print("\n🤖 Assistente: Processando...")
                response = await agent.chat(user_input)
                print(f"\n🤖 Assistente: {response}\n")
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"\n❌ Erro: {e}\n")
    
    finally:
        agent.stop()
        print("\n👋 Encerrando POC do MCP...")

if __name__ == "__main__":
    asyncio.run(main())
