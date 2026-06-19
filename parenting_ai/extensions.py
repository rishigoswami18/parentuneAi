from dataclasses import dataclass
from typing import Any

from parenting_ai.agents.orchestrator import AgentOrchestrator
from parenting_ai.auth.service import AuthService
from parenting_ai.config import AppConfig
from parenting_ai.data.ingestion import DocumentCatalogService
from parenting_ai.evaluation.service import EvaluationService
from parenting_ai.monitoring.service import MonitoringService
from parenting_ai.repositories.mysql import MySQLRepository
from parenting_ai.repositories.sqlite import SqliteRepository
from parenting_ai.retrieval.pipeline import RetrievalPipeline
from parenting_ai.services.chat import ChatService


@dataclass(slots=True)
class AppState:
    auth_service: AuthService
    chat_service: ChatService
    monitoring_service: MonitoringService
    evaluation_service: EvaluationService
    document_catalog: DocumentCatalogService
    repository: Any


def _build_repository(config: AppConfig):
    if config.db_provider == "mysql":
        return MySQLRepository(config)
    return SqliteRepository(config.sqlite_path)


def build_app_state(config: AppConfig) -> AppState:
    repository = _build_repository(config)
    monitoring_service = MonitoringService(repository)
    evaluation_service = EvaluationService(repository)
    document_catalog = DocumentCatalogService(config.document_path)
    retrieval_pipeline = RetrievalPipeline(config, document_catalog)
    orchestrator = AgentOrchestrator(config, retrieval_pipeline)
    auth_service = AuthService(config, repository)
    chat_service = ChatService(
        config=config,
        repository=repository,
        orchestrator=orchestrator,
        monitoring_service=monitoring_service,
        evaluation_service=evaluation_service,
    )
    return AppState(
        auth_service=auth_service,
        chat_service=chat_service,
        monitoring_service=monitoring_service,
        evaluation_service=evaluation_service,
        document_catalog=document_catalog,
        repository=repository,
    )