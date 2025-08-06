from .base_tool import BaseTool
from typing import Dict, Any
import json
from datetime import datetime

class GetCurrentTimeTool(BaseTool):
    """
    Ferramenta para obter a data e hora atual.
    """
    
    @property
    def name(self) -> str:
        return "get_current_time"
    
    @property
    def description(self) -> str:
        return "Obtém a data e hora atual do sistema"
    
    @property
    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {},
            "required": []
        }
    
    def execute(self, arguments: Dict[str, Any]) -> str:
        """
        Retorna a data e hora atual.
        """
        current_time = datetime.now()
        
        time_data = {
            "current_time": current_time.isoformat(),
            "formatted_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": "Local",
            "timestamp": current_time.timestamp(),
            "weekday": current_time.strftime("%A"),
            "note": "Hora local do sistema"
        }
        
        return json.dumps(time_data, indent=2, ensure_ascii=False)

# Instância global da ferramenta para ser descoberta automaticamente
tool_instance = GetCurrentTimeTool()
