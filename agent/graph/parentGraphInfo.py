from abc import ABC, abstractmethod
from typing import List, Dict, Any


class ParentGraphInfo(ABC):
    @abstractmethod
    def get_nodes(self) -> List[str]:
        pass

    @abstractmethod
    def get_edges(self) -> Dict[Any, Any]:
        pass
