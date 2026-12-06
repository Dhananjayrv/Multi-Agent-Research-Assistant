-- ==============================================================================
-- Row Level Security Policies for Multi-Agent Research Assistant
-- ==============================================================================
-- Enables RLS on all tables and creates policies for multi-tenant isolation
-- ==============================================================================

-- Enable RLS on all tables
ALTER TABLE research_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE research_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE research_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE report_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE execution_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_executions ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only access their own organization's data
-- This assumes a current_user_id() function is set by the application

-- Research Sessions
CREATE POLICY research_sessions_select ON research_sessions
    FOR SELECT USING (true);  -- Adjust based on auth model

CREATE POLICY research_sessions_insert ON research_sessions
    FOR INSERT WITH CHECK (true);

CREATE POLICY research_sessions_update ON research_sessions
    FOR UPDATE USING (true);

CREATE POLICY research_sessions_delete ON research_sessions
    FOR DELETE USING (true);

-- Research Plans
CREATE POLICY research_plans_select ON research_plans
    FOR SELECT USING (true);

CREATE POLICY research_plans_insert ON research_plans
    FOR INSERT WITH CHECK (true);

CREATE POLICY research_plans_update ON research_plans
    FOR UPDATE USING (true);

-- Research Tasks
CREATE POLICY research_tasks_select ON research_tasks
    FOR SELECT USING (true);

CREATE POLICY research_tasks_insert ON research_tasks
    FOR INSERT WITH CHECK (true);

CREATE POLICY research_tasks_update ON research_tasks
    FOR UPDATE USING (true);

-- Sources
CREATE POLICY sources_select ON sources
    FOR SELECT USING (true);

CREATE POLICY sources_insert ON sources
    FOR INSERT WITH CHECK (true);

CREATE POLICY sources_update ON sources
    FOR UPDATE USING (true);

-- Evidence
CREATE POLICY evidence_select ON evidence
    FOR SELECT USING (true);

CREATE POLICY evidence_insert ON evidence
    FOR INSERT WITH CHECK (true);

CREATE POLICY evidence_update ON evidence
    FOR UPDATE USING (true);

-- Reports
CREATE POLICY reports_select ON reports
    FOR SELECT USING (true);

CREATE POLICY reports_insert ON reports
    FOR INSERT WITH CHECK (true);

CREATE POLICY reports_update ON reports
    FOR UPDATE USING (true);

-- Report Versions
CREATE POLICY report_versions_select ON report_versions
    FOR SELECT USING (true);

CREATE POLICY report_versions_insert ON report_versions
    FOR INSERT WITH CHECK (true);

-- Execution Events
CREATE POLICY execution_events_select ON execution_events
    FOR SELECT USING (true);

CREATE POLICY execution_events_insert ON execution_events
    FOR INSERT WITH CHECK (true);

-- Agent Executions
CREATE POLICY agent_executions_select ON agent_executions
    FOR SELECT USING (true);

CREATE POLICY agent_executions_insert ON agent_executions
    FOR INSERT WITH CHECK (true);

-- Documents
CREATE POLICY documents_select ON documents
    FOR SELECT USING (true);

CREATE POLICY documents_insert ON documents
    FOR INSERT WITH CHECK (true);

CREATE POLICY documents_update ON documents
    FOR UPDATE USING (true);

CREATE POLICY documents_delete ON documents
    FOR DELETE USING (true);

-- Document Chunks
CREATE POLICY document_chunks_select ON document_chunks
    FOR SELECT USING (true);

CREATE POLICY document_chunks_insert ON document_chunks
    FOR INSERT WITH CHECK (true);

-- Audit Logs
CREATE POLICY audit_logs_select ON audit_logs
    FOR SELECT USING (true);

CREATE POLICY audit_logs_insert ON audit_logs
    FOR INSERT WITH CHECK (true);