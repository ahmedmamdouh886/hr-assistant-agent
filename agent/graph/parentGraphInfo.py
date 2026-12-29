from abc import ABC, abstractmethod
from typing import Any, Dict, List


class ParentGraphInfo(ABC):
    @abstractmethod
    def get_nodes(self) -> List[str]:
        pass

    @abstractmethod
    def get_edges(self) -> Dict[Any, Any]:
        pass
