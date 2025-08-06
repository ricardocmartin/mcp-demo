from .base_tool import BaseTool
from typing import Dict, Any
import json
from datetime import datetime
import random

class RandomNumberTool(BaseTool):
    """
    Ferramenta para gerar números aleatórios.
    """
    
    @property
    def name(self) -> str:
        return "random_number"
    
    @property
    def description(self) -> str:
        return "Gera um número aleatório dentro de um intervalo especificado"
    
    @property
    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "min": {
                    "type": "number",
                    "description": "Valor mínimo (inclusive)"
                },
                "max": {
                    "type": "number",
                    "description": "Valor máximo (inclusive)"
                }
            },
            "required": ["min", "max"]
        }
    
    def execute(self, arguments: Dict[str, Any]) -> str:
        """
        Gera um número aleatório dentro do intervalo especificado.
        """
        if not self.validate_arguments(arguments):
            return json.dumps({
                "error": "Argumentos inválidos. É necessário fornecer os parâmetros 'min' e 'max'."
            })
        
        min_value = float(arguments.get("min", 0))
        max_value = float(arguments.get("max", 10))
        
        if min_value > max_value:
            return json.dumps({
                "error": "Valor mínimo não pode ser maior que o valor máximo."
            })
        
        # Gera um número aleatório
        random_value = random.uniform(min_value, max_value)
        
        # Se ambos forem inteiros, retorna um inteiro
        if min_value.is_integer() and max_value.is_integer():
            random_value = int(random.randint(int(min_value), int(max_value)))
        
        return json.dumps({
            "min": min_value,
            "max": max_value,
            "random_value": random_value,
            "timestamp": datetime.now().isoformat()
        }, indent=2)

# Instância global da ferramenta para ser descoberta automaticamente
tool_instance = RandomNumberTool()
