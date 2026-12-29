import sqlite3
from abc import ABC

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START
from langgraph.graph.state import CompiledStateGraph
from langsmith import traceable

from agent.llm.utils.RecruitingManager import RecruitingManager
from domain.job.repository.job import JobRepository

from .parentGraphInfo import ParentGraphInfo


class ParentGraph(ABC):
    def __init__(self):
        # By default, Python's sqlite3 module raises a ProgrammingError if you try to use a connection object in a different thread than the one that created it.
        # Setting check_same_thread to False bypasses that check.
        self.db_connection = sqlite3.connect(
            database="checkpoints.sqlite", check_same_thread=False
        )
        self.memory_saver = SqliteSaver(conn=self.db_connection)
        self.recruiting_manager = RecruitingManager()
        self.job_repo = JobRepository(self.db_connection)

    def add_nodes(self, graphBuilder):
        if not hasattr(self, "graph_info"):
            raise AttributeError("graph_info property not defined.")

        if not isinstance(self.graph_info, ParentGraphInfo):
            raise AttributeError(
                "graph_info property must be an instance of ParentGraphInfo."
            )

        # Add nodes.
        for node in self.graph_info.get_nodes():
            self._validate_node_against_class_method(node)

            method = getattr(self, node, None)

            graphBuilder.add_node(node, method)

    def add_edges(self, graphBuilder):
        if not hasattr(self, "graph_info"):
            raise AttributeError("graph_info property not defined.")

        if not isinstance(self.graph_info, ParentGraphInfo):
            raise AttributeError(
                "graph_info property must be an instance of ParentGraphInfo."
            )

        # Add edges.
        for from_node, to_node in self.graph_info.get_edges().items():
            if from_node != START:
                self._validate_node_against_class_method(from_node)

            if to_node != END:
                self._validate_node_against_class_method(to_node)

            graphBuilder.add_edge(from_node, to_node)

    def add_conditional_edge(self, graphBuilder):
        if not hasattr(self, "graph_info"):
            raise AttributeError("graph_info property not defined.")

        if not isinstance(self.graph_info, ParentGraphInfo):
            raise AttributeError(
                "graph_info property must be an instance of ParentGraphInfo."
            )

        # Add conditional edges.
        for conditional_edge in self.graph_info.get_conditional_edges():
            graphBuilder.add_conditional_edges(
                conditional_edge["source"],
                conditional_edge["path"],
                conditional_edge["path_map"],
            )

    def _validate_node_against_class_method(self, node_name: str) -> None:
        """
        Validate the node against a class method.

        Args:
            node_name (str): Node name.
        returns:
            None
        """

        method = getattr(self, node_name, None)

        if not callable(method):
            raise AttributeError(
                f"Method '{node_name}' not found on {self.__class__.__name__}"
            )

    def draw_graph(self, save_path: str = "graph.png"):
        """
        Draw graph and save it to disk.

        Args:
            save_path (str): Image path.
        """

        if not hasattr(self, "graph"):
            raise AttributeError("graph property not defined.")

        if not isinstance(self.graph, CompiledStateGraph):
            raise AttributeError(
                "graph property must be an instance of CompiledStateGraph."
            )

        img_bytes = self.graph.get_graph().draw_mermaid_png()
        with open(save_path, "wb") as f:
            f.write(img_bytes)

        print(f"Graph image saved to {save_path}")

    @traceable
    def run(self, input_data, conf):

        if not hasattr(self, "graph"):
            raise AttributeError("graph property not defined.")

        if not isinstance(self.graph, CompiledStateGraph):
            raise AttributeError(
                "graph property must be an instance of CompiledStateGraph."
            )

        # The invoke method handles whether input_data is a dict (new run) or a Command (resume)
        return self.graph.invoke(input_data, config=conf)
