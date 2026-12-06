"""
Initial database schema for Multi-Agent Research Assistant.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB, ENUM

# revision identifiers, used by Alembic.
revision: str = '001_initial_schema'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Enum types
research_status_enum = ENUM(
    'queued', 'planning', 'researching', 'critiquing', 'reflecting',
    'writing', 'completed', 'failed', 'cancelled', 'paused',
    name='research_status_enum', create_type=True
)

research_depth_enum = ENUM(
    'quick', 'standard', 'deep',
    name='research_depth_enum', create_type=True
)

source_type_enum = ENUM(
    'web', 'arxiv', 'document', 'internal',
    name='source_type_enum', create_type=True
)

verification_status_enum = ENUM(
    'verified', 'partially_supported', 'unsupported', 'conflicting', 'verification_unavailable',
    name='verification_status_enum', create_type=True
)


def upgrade() -> None:
    # Create enum types first
    research_status_enum.create(op.get_bind(), checkfirst=True)
    research_depth_enum.create(op.get_bind(), checkfirst=True)
    source_type_enum.create(op.get_bind(), checkfirst=True)
    verification_status_enum.create(op.get_bind(), checkfirst=True)

    # research_sessions
    op.create_table(
        'research_sessions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('question', sa.Text(), nullable=False),
        sa.Column('depth', sa.Enum('quick', 'standard', 'deep', name='research_depth_enum', create_type=False), nullable=False, server_default='standard'),
        sa.Column('preferred_domains', JSONB, nullable=False, server_default='[]'),
        sa.Column('model_provider', sa.String(50), nullable=True),
        sa.Column('model_name', sa.String(100), nullable=True),
        sa.Column('status', sa.Enum('queued', 'planning', 'researching', 'critiquing', 'reflecting', 'writing', 'completed', 'failed', 'cancelled', 'paused', name='research_status_enum', create_type=False), nullable=False, server_default='queued'),
        sa.Column('progress', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('current_step', sa.String(100), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # research_plans
    op.create_table(
        'research_plans',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('research_sessions.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('sub_questions', JSONB, nullable=False),
        sa.Column('estimated_sources', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('estimated_duration_seconds', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_revisions', sa.Integer(), nullable=False, server_default='2'),
        sa.Column('max_steps', sa.Integer(), nullable=False, server_default='10'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # research_tasks
    op.create_table(
        'research_tasks',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('research_sessions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('sub_question', sa.Text(), nullable=False),
        sa.Column('agent_type', sa.String(50), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('result', JSONB, nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('step_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # sources
    op.create_table(
        'sources',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('research_sessions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('task_id', UUID(as_uuid=True), sa.ForeignKey('research_tasks.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('url', sa.Text(), nullable=True),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('source_type', sa.Enum('web', 'arxiv', 'document', 'internal', name='source_type_enum', create_type=False), nullable=False),
        sa.Column('domain', sa.String(255), nullable=True),
        sa.Column('publication_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('content', sa.Text(), nullable=True),
        sa.Column('content_hash', sa.String(64), nullable=False, index=True),
        sa.Column('credibility_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('authority_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('relevance_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('recency_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('is_off_topic', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # evidence
    op.create_table(
        'evidence',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('research_sessions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('source_id', UUID(as_uuid=True), sa.ForeignKey('sources.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('claim', sa.Text(), nullable=False),
        sa.Column('excerpt', sa.Text(), nullable=False),
        sa.Column('offset_start', sa.Integer(), nullable=False),
        sa.Column('offset_end', sa.Integer(), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('verification_status', sa.Enum('verified', 'partially_supported', 'unsupported', 'conflicting', 'verification_unavailable', name='verification_status_enum', create_type=False), nullable=False, server_default='verification_unavailable'),
        sa.Column('supporting_sources', JSONB, nullable=False, server_default='[]'),
        sa.Column('contradicting_sources', JSONB, nullable=False, server_default='[]'),
        sa.Column('verification_notes', sa.Text(), nullable=True),
        sa.Column('verified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # reports
    op.create_table(
        'reports',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('research_sessions.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('executive_summary', sa.Text(), nullable=False),
        sa.Column('methodology', sa.Text(), nullable=False),
        sa.Column('findings', JSONB, nullable=False),
        sa.Column('conflicting_findings', JSONB, nullable=False, server_default='[]'),
        sa.Column('limitations', JSONB, nullable=False, server_default='[]'),
        sa.Column('conclusions', JSONB, nullable=False, server_default='[]'),
        sa.Column('recommendations', JSONB, nullable=False, server_default='[]'),
        sa.Column('source_references', JSONB, nullable=False, server_default='[]'),
        sa.Column('markdown_content', sa.Text(), nullable=False),
        sa.Column('html_content', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # report_versions
    op.create_table(
        'report_versions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('report_id', UUID(as_uuid=True), sa.ForeignKey('reports.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('markdown_content', sa.Text(), nullable=False),
        sa.Column('change_summary', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # execution_events
    op.create_table(
        'execution_events',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('research_sessions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('event_type', sa.String(50), nullable=False, index=True),
        sa.Column('agent_name', sa.String(50), nullable=True, index=True),
        sa.Column('task_id', UUID(as_uuid=True), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('token_usage', JSONB, nullable=True),
        sa.Column('cost_usd', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # agent_executions
    op.create_table(
        'agent_executions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('research_sessions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('agent_name', sa.String(50), nullable=False, index=True),
        sa.Column('task_id', UUID(as_uuid=True), nullable=True),
        sa.Column('model_provider', sa.String(50), nullable=False),
        sa.Column('model_name', sa.String(100), nullable=False),
        sa.Column('input_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('output_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('cost_usd', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('duration_ms', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # documents
    op.create_table(
        'documents',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('filename', sa.String(255), nullable=False),
        sa.Column('file_type', sa.String(50), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('chunks_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('content_hash', sa.String(64), nullable=False, index=True),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # document_chunks
    op.create_table(
        'document_chunks',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', UUID(as_uuid=True), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('section_title', sa.String(255), nullable=True),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('qdrant_point_id', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # audit_logs
    op.create_table(
        'audit_logs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(100), nullable=False, index=True),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', UUID(as_uuid=True), nullable=True),
        sa.Column('details', JSONB, nullable=False, server_default='{}'),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('result', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Create indexes
    op.create_index('ix_research_sessions_status', 'research_sessions', ['status'])
    op.create_index('ix_research_sessions_created_at', 'research_sessions', ['created_at'])
    op.create_index('ix_research_tasks_session_status', 'research_tasks', ['session_id', 'status'])
    op.create_index('ix_research_tasks_agent_type', 'research_tasks', ['agent_type'])
    op.create_index('ix_sources_session_hash', 'sources', ['session_id', 'content_hash'])
    op.create_index('ix_sources_credibility', 'sources', ['credibility_score'])
    op.create_index('ix_evidence_session_claim', 'evidence', ['session_id', 'claim'])
    op.create_index('ix_evidence_verification', 'evidence', ['verification_status'])
    op.create_index('ix_execution_events_session_type', 'execution_events', ['session_id', 'event_type'])
    op.create_index('ix_execution_events_timestamp', 'execution_events', ['created_at'])
    op.create_index('ix_agent_executions_session_agent', 'agent_executions', ['session_id', 'agent_name'])
    op.create_index('ix_agent_executions_provider', 'agent_executions', ['model_provider'])
    op.create_index('ix_documents_hash', 'documents', ['content_hash'])
    op.create_index('ix_documents_status', 'documents', ['status'])
    op.create_index('ix_document_chunks_doc_idx', 'document_chunks', ['document_id', 'chunk_index'])
    op.create_index('ix_document_chunks_qdrant', 'document_chunks', ['qdrant_point_id'])
    op.create_index('ix_audit_logs_user_action', 'audit_logs', ['user_id', 'action'])
    op.create_index('ix_audit_logs_resource', 'audit_logs', ['resource_type', 'resource_id'])
    op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['created_at'])

    # Unique constraints
    op.create_unique_constraint('uq_source_session_hash', 'sources', ['session_id', 'content_hash'])
    op.create_unique_constraint('uq_report_version', 'report_versions', ['report_id', 'version_number'])


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('audit_logs')
    op.drop_table('document_chunks')
    op.drop_table('documents')
    op.drop_table('agent_executions')
    op.drop_table('execution_events')
    op.drop_table('report_versions')
    op.drop_table('reports')
    op.drop_table('evidence')
    op.drop_table('sources')
    op.drop_table('research_tasks')
    op.drop_table('research_plans')
    op.drop_table('research_sessions')

    # Drop enum types
    op.execute('DROP TYPE IF EXISTS verification_status_enum')
    op.execute('DROP TYPE IF EXISTS source_type_enum')
    op.execute('DROP TYPE IF EXISTS research_depth_enum')
    op.execute('DROP TYPE IF EXISTS research_status_enum')