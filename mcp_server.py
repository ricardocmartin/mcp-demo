# Modificação no mcp_server_refactored.py

import os
import sys
import json
import asyncio
import importlib
import inspect
import pkgutil
import dataclasses
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Union, Type
from datetime import datetime
import math
import traceback  # Adicionado para melhor debug

# Importação do pacote de ferramentas
# Adicionar tratamento de erro aqui
try:
    import tools
except ImportError:
    print("ERRO: Pacote 'tools' não encontrado. Verifique o diretório.", file=sys.stderr)
    tools = None

@dataclass
class MCPResource:
    """Representa um recurso disponível no servidor MCP."""
    uri: str
    name: str
    description: str
    mediaType: str

@dataclass
class MCPTool:
    """Representa uma ferramenta disponível no servidor MCP."""
    name: str
    description: str
    inputSchema: Dict[str, Any]

@dataclass
class MCPRequest:
    """Representa uma requisição no formato JSON-RPC."""
    jsonrpc: str
    id: str
    method: str
    params: Dict[str, Any]

@dataclass
class MCPResponse:
    """Representa uma resposta no formato JSON-RPC."""
    jsonrpc: str
    id: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None

class MCPServer:
    """
    Servidor MCP (Model Context Protocol) que gerencia recursos e ferramentas.
    """
    
    def __init__(self):
        """Inicializa o servidor MCP."""
        self.resources = []
        self.tools = []
        self.tool_instances = {}  # Instâncias das ferramentas
        
        # Configura recursos e ferramentas
        self._setup_resources()
        
        # Tenta descobrir ferramentas, mas mantém ferramentas hardcoded como fallback
        try:
            self._discover_tools()
            # Se não encontrou nenhuma ferramenta, use o fallback
            if not self.tools:
                print("AVISO: Nenhuma ferramenta descoberta, usando ferramentas padrão.", file=sys.stderr)
                self._setup_default_tools()
        except Exception as e:
            print(f"ERRO ao descobrir ferramentas: {e}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            self._setup_default_tools()
    
    def _setup_resources(self):
        """Configura os recursos disponíveis no servidor."""
        self.resources = [
            MCPResource(
                uri="time",
                name="Current Time",
                description="The current server time",
                mediaType="text/plain"
            ),
            MCPResource(
                uri="readme",
                name="Readme",
                description="Instructions for using the MCP service",
                mediaType="text/markdown"
            )
        ]
    
    def _setup_default_tools(self):
        """
        Configura ferramentas padrão caso a descoberta automática falhe.
        """
        print("Usando ferramentas padrão hardcoded.", file=sys.stderr)
        self.tools = [
            MCPTool(
                name="get_weather",
                description="Obtém informações meteorológicas para uma cidade específica",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "Nome da cidade"}
                    },
                    "required": ["city"]
                }
            ),
            MCPTool(
                name="calculate",
                description="Realiza cálculos matemáticos a partir de expressões",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "expression": {"type": "string", "description": "Expressão matemática"}
                    },
                    "required": ["expression"]
                }
            ),
            MCPTool(
                name="get_current_time",
                description="Obtém a data e hora atual do sistema",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            )
        ]
    
    def _discover_tools(self):
        """
        Descobre automaticamente as ferramentas disponíveis no pacote tools.
        Procura por classes que herdam de BaseTool e têm uma instância global 'tool_instance'.
        """
        # Verifica se o módulo tools existe
        if tools is None:
            print("ERRO: Módulo tools não encontrado.", file=sys.stderr)
            return
        
        # Se não conseguir importar a classe base, retorna
        try:
            from tools.base_tool import BaseTool
        except ImportError:
            print("ERRO: Não foi possível importar BaseTool.", file=sys.stderr)
            return
        
        # Lista para armazenar ferramentas descobertas
        self.tools = []
        self.tool_instances = {}
        
        # Procura por todos os módulos no pacote tools
        try:
            print(f"Pacote tools: {tools.__path__}", file=sys.stderr)
            for finder, module_name, is_pkg in pkgutil.iter_modules(tools.__path__):
                if module_name == "base_tool":
                    continue  # Pula o módulo base
                    
                try:
                    # Importa o módulo
                    print(f"Tentando importar: tools.{module_name}", file=sys.stderr)
                    module = importlib.import_module(f"tools.{module_name}")
                    
                    # Verifica se o módulo tem uma instância da ferramenta
                    if hasattr(module, "tool_instance"):
                        tool_obj = getattr(module, "tool_instance")
                        
                        # Verifica se é uma instância de BaseTool
                        if isinstance(tool_obj, BaseTool):
                            # Adiciona a ferramenta à lista
                            mcp_tool = MCPTool(
                                name=tool_obj.name,
                                description=tool_obj.description,
                                inputSchema=tool_obj.input_schema
                            )
                            self.tools.append(mcp_tool)
                            self.tool_instances[tool_obj.name] = tool_obj
                            print(f"Descoberta ferramenta: {tool_obj.name}", file=sys.stderr)
                        else:
                            print(f"AVISO: {module_name}.tool_instance não é instância de BaseTool", file=sys.stderr)
                    else:
                        print(f"AVISO: {module_name} não tem atributo tool_instance", file=sys.stderr)
                
                except Exception as e:
                    print(f"ERRO ao carregar ferramenta {module_name}: {str(e)}", file=sys.stderr)
        except Exception as e:
            print(f"ERRO ao iterar módulos: {str(e)}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
    
    async def handle_request(self, request_str: str) -> str:
        """
        Processa uma requisição JSON-RPC.
        
        Args:
            request_str: Requisição no formato JSON
            
        Returns:
            str: Resposta no formato JSON
        """
        try:
            # Verifica se a string está vazia
            if not request_str or request_str.isspace():
                return json.dumps({
                    "jsonrpc": "2.0",
                    "id": "1",
                    "error": {
                        "code": -32700,
                        "message": "Requisição vazia"
                    }
                })
            
            # Deserializa a requisição
            request_data = json.loads(request_str)
            request = MCPRequest(
                jsonrpc=request_data.get("jsonrpc", "2.0"),
                id=request_data.get("id", "1"),
                method=request_data.get("method", ""),
                params=request_data.get("params", {})
            )
            
            # Roteamento da requisição
            if request.method == "initialize":
                result = self._handle_initialize(request.params)
            elif request.method == "resources/list":
                result = self._handle_list_resources(request.params)
            elif request.method == "resources/read":
                result = self._handle_read_resource(request.params)
            elif request.method == "tools/list":
                result = self._handle_list_tools(request.params)
            elif request.method == "tools/call":
                result = await self._handle_call_tool(request.params)
            else:
                # Método não suportado
                return json.dumps({
                    "jsonrpc": "2.0",
                    "id": request.id,
                    "error": {
                        "code": -32601,
                        "message": f"Método não suportado: {request.method}"
                    }
                })
            
            # Retorna a resposta
            response = {
                "jsonrpc": "2.0",
                "id": request.id,
                "result": result
            }
            
            # Debug da resposta
            response_str = json.dumps(response)
            print(f"Enviando resposta: {response_str[:100]}...", file=sys.stderr)
            return response_str
            
        except json.JSONDecodeError as e:
            # Erro na decodificação do JSON
            error_msg = f"Erro ao decodificar JSON: {str(e)}, conteúdo: {request_str[:100]}"
            print(error_msg, file=sys.stderr)
            return json.dumps({
                "jsonrpc": "2.0",
                "id": "1",
                "error": {
                    "code": -32700,
                    "message": error_msg
                }
            })
        except Exception as e:
            # Erro geral
            error_msg = f"Erro interno: {str(e)}"
            print(error_msg, file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            return json.dumps({
                "jsonrpc": "2.0",
                "id": "1",
                "error": {
                    "code": -32603,
                    "message": error_msg
                }
            })
    
    def _handle_initialize(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa a requisição 'initialize'.
        """
        return {
            "name": "MCP Service",
            "version": "1.0.0",
            "status": "running",
            "capabilities": {
                "resources": True,
                "tools": True
            }
        }
    
    def _handle_list_resources(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa a requisição 'resources/list'.
        """
        return {
            "resources": [dataclasses.asdict(resource) for resource in self.resources]
        }
    
    def _handle_read_resource(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa a requisição 'resources/read'.
        """
        uri = params.get("uri", "")
        
        # Procura o recurso com o URI especificado
        for resource in self.resources:
            if resource.uri == uri:
                content = ""
                
                # Gera o conteúdo com base no URI
                if uri == "time":
                    content = f"Current server time: {datetime.now().isoformat()}"
                elif uri == "readme":
                    content = """# MCP Service
                    
This is a Model Context Protocol service that provides resources and tools.

## Resources
- time: Current server time
- readme: This readme

## Tools
Use 'tools/list' to get all available tools.
Use 'tools/call' to call a specific tool.
"""
                
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": content
                        }
                    ],
                    "mediaType": resource.mediaType
                }
        
        # Recurso não encontrado
        raise Exception(f"Recurso não encontrado: {uri}")
    
    def _handle_list_tools(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa a requisição 'tools/list'.
        """
        return {
            "tools": [dataclasses.asdict(tool) for tool in self.tools]
        }
    
    async def _handle_call_tool(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa a requisição 'tools/call'.
        """
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})
        
        print(f"Chamando ferramenta: {tool_name} com args: {arguments}", file=sys.stderr)
        
        # Verifica se a ferramenta existe em tool_instances
        if tool_name in self.tool_instances:
            # Usa a instância da ferramenta
            try:
                tool_instance = self.tool_instances[tool_name]
                result = tool_instance.execute(arguments)
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": result
                        }
                    ]
                }
            except Exception as e:
                error_msg = f"Erro ao executar ferramenta {tool_name}: {str(e)}"
                print(error_msg, file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                raise Exception(error_msg)
        
        # Fallback para implementações hardcoded
        if tool_name == "get_weather":
            return await self._get_weather(arguments)
        elif tool_name == "calculate":
            return await self._calculate(arguments)
        elif tool_name == "get_current_time":
            return await self._get_current_time(arguments)
        else:
            raise Exception(f"Ferramenta não encontrada: {tool_name}")
    
    async def _get_weather(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Implementação hardcoded da ferramenta get_weather.
        """
        city = arguments.get("city", "Unknown")
        
        weather_data = {
            "city": city,
            "temperature": 25,
            "humidity": 60,
            "description": "Ensolarado",
            "timestamp": datetime.now().isoformat(),
            "note": "Dados simulados para demonstração MCP"
        }
        
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(weather_data, indent=2, ensure_ascii=False)
                }
            ]
        }
    
    async def _calculate(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Implementação hardcoded da ferramenta calculate.
        """
        expression = arguments.get("expression", "")
        
        try:
            # Define funções matemáticas seguras
            safe_dict = {
                "abs": abs, "round": round, "min": min, "max": max,
                "pow": pow, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
                "tan": math.tan, "log": math.log, "log10": math.log10,
                "exp": math.exp, "pi": math.pi, "e": math.e
            }
            
            # Avalia a expressão de forma segura
            result = eval(expression, {"__builtins__": {}}, safe_dict)
            
            result_data = {
                "expression": expression,
                "result": result,
                "timestamp": datetime.now().isoformat()
            }
            
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(result_data, indent=2)
                    }
                ]
            }
        except Exception as e:
            raise Exception(f"Erro no cálculo: {str(e)}")
    
    async def _get_current_time(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Implementação hardcoded da ferramenta get_current_time.
        """
        current_time = datetime.now()
        
        time_data = {
            "current_time": current_time.isoformat(),
            "formatted_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": "Local",
            "timestamp": current_time.timestamp(),
            "weekday": current_time.strftime("%A")
        }
        
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(time_data, indent=2, ensure_ascii=False)
                }
            ]
        }

async def main():
    """
    Função principal que inicializa o servidor e processa requisições.
    """
    # Inicializa o servidor
    try:
        server = MCPServer()
        print("Servidor MCP iniciado. Aguardando requisições...", file=sys.stderr)
        sys.stderr.flush()  # Garante que o erro seja visível
        
        # Loop principal
        while True:
            try:
                # Lê a requisição da entrada padrão
                loop = asyncio.get_event_loop()
                request_str = await loop.run_in_executor(None, sys.stdin.readline)
                
                if not request_str:
                    print("Entrada padrão fechada. Encerrando servidor.", file=sys.stderr)
                    break
                
                # Debug da requisição
                print(f"Recebido: {request_str.strip()}", file=sys.stderr)
                
                # Processa a requisição
                response_str = await server.handle_request(request_str)
                
                # Envia a resposta para a saída padrão
                print(response_str, flush=True)
                
            except asyncio.CancelledError:
                print("Operação cancelada. Encerrando servidor.", file=sys.stderr)
                break
            except Exception as e:
                print(f"Erro no processamento da requisição: {str(e)}", file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                
                # Envia uma resposta de erro para evitar que o cliente fique esperando
                error_response = json.dumps({
                    "jsonrpc": "2.0",
                    "id": "1",
                    "error": {
                        "code": -32603,
                        "message": f"Erro interno: {str(e)}"
                    }
                })
                print(error_response, flush=True)
    except Exception as e:
        print(f"Erro fatal na inicialização do servidor: {str(e)}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    # Executa o loop assíncrono
    asyncio.run(main())
