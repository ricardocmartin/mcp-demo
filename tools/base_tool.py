from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import json

class BaseTool(ABC):
    """
    Classe base para todas as ferramentas MCP.
    Cada ferramenta deve herdar desta classe e implementar os métodos abstratos.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Nome único da ferramenta."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Descrição da funcionalidade da ferramenta."""
        pass
    
    @property
    @abstractmethod
    def input_schema(self) -> Dict[str, Any]:
        """Esquema JSON que descreve os parâmetros de entrada."""
        pass
    
    @abstractmethod
    def execute(self, arguments: Dict[str, Any]) -> str:
        """
        Executa a ferramenta com os argumentos fornecidos.
        
        Args:
            arguments: Dicionário com os argumentos da ferramenta
            
        Returns:
            str: Resultado da execução em formato de texto
        """
        pass
    
    def validate_arguments(self, arguments: Dict[str, Any]) -> bool:
        """
        Valida os argumentos de entrada conforme o esquema.
        
        Args:
            arguments: Argumentos a serem validados
            
        Returns:
            bool: True se válidos, False caso contrário
        """
        # Implementação básica de validação
        required = self.input_schema.get("required", [])
        properties = self.input_schema.get("properties", {})
        
        # Verifica campos obrigatórios
        for field in required:
            if field not in arguments:
                return False
        
        # Verifica tipos básicos (implementação simplificada)
        for field, value in arguments.items():
            if field in properties:
                expected_type = properties[field].get("type")
                if expected_type == "string" and not isinstance(value, str):
                    return False
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    return False
        
        return True
    
    def to_mcp_tool(self) -> Dict[str, Any]:
        """
        Converte a ferramenta para o formato MCP Tool.
        
        Returns:
            dict: Representação da ferramenta no formato MCP
        """
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema
        }
