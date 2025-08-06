from .base_tool import BaseTool
from typing import Dict, Any
import json
from datetime import datetime

class GetWeatherTool(BaseTool):
    """
    Ferramenta para obter informações meteorológicas de uma cidade.
    """
    
    @property
    def name(self) -> str:
        return "get_weather"
    
    @property
    def description(self) -> str:
        return "Obtém informações meteorológicas para uma cidade específica"
    
    @property
    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "Nome da cidade para consultar o clima"
                }
            },
            "required": ["city"]
        }
    
    def execute(self, arguments: Dict[str, Any]) -> str:
        """
        Executa a consulta de clima para a cidade especificada.
        """
        if not self.validate_arguments(arguments):
            return json.dumps({
                "error": "Argumentos inválidos. É necessário fornecer o parâmetro 'city'."
            })
        
        city = arguments.get("city", "Cidade Desconhecida")
        
        # Simula dados meteorológicos (em uma implementação real, 
        # aqui seria feita uma chamada para uma API de clima)
        weather_data = {
            "city": city,
            "temperature": 25,
            "humidity": 60,
            "description": "Ensolarado",
            "timestamp": datetime.now().isoformat(),
            "note": "Dados simulados para demonstração MCP"
        }
        
        return json.dumps(weather_data, indent=2, ensure_ascii=False)

# Instância global da ferramenta para ser descoberta automaticamente
tool_instance = GetWeatherTool()
