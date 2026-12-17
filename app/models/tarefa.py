from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.ext.associationproxy import AssociationProxy, association_proxy
from sqlalchemy.ext.orderinglist import ordering_list
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


# Tags em tabela própria: funciona igual no PostgreSQL e no SQLite dos testes
# (ARRAY só existe no PostgreSQL) e permite filtrar pela tag exata.
class TarefaTag(Base):
    __tablename__ = 'tarefa_tags'

    tarefa_id: Mapped[UUID] = mapped_column(
        ForeignKey('tarefas.id', ondelete='CASCADE'),
        primary_key=True,
        init=False,
    )
    # Preserva a ordem em que as tags foram enviadas.
    posicao: Mapped[int] = mapped_column(primary_key=True, init=False)
    tag: Mapped[str] = mapped_column(String(50))


class Tarefa(Base):
    __tablename__ = 'tarefas'
    __table_args__ = (
        # O banco garante o mínimo mesmo para quem não passa pelo schema.
        CheckConstraint('length(titulo) >= 10', name='titulo_minimo'),
    )

    id: Mapped[UUID] = mapped_column(
        primary_key=True, init=False, default_factory=uuid4
    )
    titulo: Mapped[str] = mapped_column(String(80))
    descricao: Mapped[str | None] = mapped_column(Text, default=None)
    # Precisa vir antes de `tags`, que escreve nesta lista no construtor.
    itens_tag: Mapped[list[TarefaTag]] = relationship(
        order_by=TarefaTag.posicao,
        collection_class=ordering_list('posicao'),
        cascade='all, delete-orphan',
        lazy='selectin',
        init=False,
        default_factory=list,
    )
    tags: AssociationProxy[list[str]] = association_proxy(
        'itens_tag',
        'tag',
        creator=lambda tag: TarefaTag(tag=tag),
        default_factory=list,
    )
    concluida: Mapped[bool] = mapped_column(default=False)
    # Pode ser nulo: tarefas gravadas antes de existirem usuários continuam no
    # banco, sem aparecer na API. Excluir o usuário exclui as tarefas dele.
    usuario_id: Mapped[UUID | None] = mapped_column(
        ForeignKey('usuarios.id', ondelete='CASCADE'),
        default=None,
        index=True,
    )
    data_criacao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), init=False
    )
    data_atualizacao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        init=False,
    )
