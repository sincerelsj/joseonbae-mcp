CREATE OR REPLACE VIEW joseonbae.project_goals WITH (security_invoker=true) AS
SELECT id AS project_id, revision, b->>'title' AS title, b->>'purpose' AS goal, b->>'target_user' AS audience,
 b->>'success_criteria' AS success_criteria, s->>'topic' AS topic, b->'deliverables' AS deliverables,
 b->>'submission_format' AS submission_format, b->>'requirements' AS requirements, b->'details' AS details,
 (b->>'start_date')::date AS start_on, (b->>'due_date')::date AS due_on, (b->>'due_time')::time AS due_kst,
 s->>'goal_version' AS goal_version, b->>'team_size' AS expected_members
FROM joseonbae.projects, LATERAL (SELECT state::jsonb s, state::jsonb->'brief' b) d;

CREATE OR REPLACE VIEW joseonbae.team_members WITH (security_invoker=true) AS
SELECT id AS project_id, revision, m->>'name' AS member, m->>'role' AS suggested_role,
 state::jsonb->'preferences'->(m->>'name') AS preferences, state::jsonb->'availability'->(m->>'name') AS availability,
 CASE WHEN state::jsonb->'draft'->>'id' IS NOT NULL THEN state::jsonb->'draft'->'reviews'->(m->>'name')
 ELSE state::jsonb->'plan'->'reviews'->(m->>'name') END AS assignment_response
FROM joseonbae.projects, LATERAL jsonb_array_elements(state::jsonb->'brief'->'members') m;

CREATE OR REPLACE VIEW joseonbae.team_ideas WITH (security_invoker=true) AS
SELECT id AS project_id, revision, idea, ordinal AS idea_no
FROM joseonbae.projects, LATERAL jsonb_array_elements_text(state::jsonb->'ideas') WITH ORDINALITY AS a(idea,ordinal);

CREATE OR REPLACE VIEW joseonbae.meeting_minutes WITH (security_invoker=true) AS
SELECT id AS project_id, revision, m->>'id' AS meeting_id, (m->>'held_at')::timestamptz AS held_at,
 m->'attendees' AS attendees, m->'agenda' AS agenda, m->>'notes' AS notes, m->'decisions' AS decisions,
 m->'open_questions' AS open_questions, m->'actions' AS actions, (m->>'next_check_at')::timestamptz AS next_check_at,
 m->>'goal' AS goal_at_meeting, m->>'goal_version' AS goal_version, (m->>'recorded_at')::timestamptz AS recorded_at
FROM joseonbae.projects, LATERAL jsonb_array_elements(state::jsonb->'minutes') m;

CREATE OR REPLACE VIEW joseonbae.meeting_actions WITH (security_invoker=true) AS
SELECT project_id, revision, meeting_id, n AS action_no, a->>'title' AS task, a->>'owner' AS assignee,
 (a->>'due')::date AS due_on, (a->>'due_time')::time AS due_kst, a->>'output' AS expected_output, a->>'done_when' AS done_when
FROM joseonbae.meeting_minutes, LATERAL jsonb_array_elements(actions) WITH ORDINALITY AS items(a,n);

CREATE OR REPLACE VIEW joseonbae.project_tasks WITH (security_invoker=true) AS
SELECT id AS project_id, revision, p.kind AS plan_kind, p.data->>'id' AS plan_id,
 p.data->>'inputs_id'=s->>'goal_version' AS matches_goal, n AS task_no, t->>'title' AS task, t->>'owner' AS assignee,
 (t->>'due')::date AS due_on, (t->>'due_time')::time AS due_kst, t->>'output' AS expected_output,
 t->>'milestone' AS milestone, t->>'done_when' AS done_when, t->>'meeting_id' AS meeting_id, t->>'status' AS status,
 (t->>'work_minutes')::int AS work_minutes, (t->>'coordination_minutes')::int AS coordination_minutes
FROM joseonbae.projects, LATERAL (SELECT state::jsonb s) d,
 LATERAL (VALUES ('draft',s->'draft'),('approved',s->'plan')) p(kind,data),
 LATERAL jsonb_array_elements(p.data->'tasks') WITH ORDINALITY AS items(t,n);

CREATE OR REPLACE VIEW joseonbae.project_schedule WITH (security_invoker=true) AS
SELECT project_id, revision, 'submission' AS kind, title, NULL::text AS assignee, due_on, due_kst,
 NULL::text AS meeting_id, 'deadline' AS status FROM joseonbae.project_goals WHERE due_on IS NOT NULL
UNION ALL SELECT project_id,revision,'task',task,assignee,due_on,due_kst,meeting_id,
 CASE WHEN matches_goal IS FALSE THEN 'review' WHEN plan_kind='draft' THEN 'draft' ELSE status END FROM joseonbae.project_tasks
UNION ALL SELECT project_id,revision,'follow_up',coalesce(agenda->>0,'회의 후속 확인'),NULL,
 (next_check_at AT TIME ZONE 'Asia/Seoul')::date,(next_check_at AT TIME ZONE 'Asia/Seoul')::time,meeting_id,
 CASE WHEN m.goal_version=g.goal_version THEN 'checkpoint' ELSE 'review' END
 FROM joseonbae.meeting_minutes m JOIN joseonbae.project_goals g USING(project_id,revision) WHERE next_check_at IS NOT NULL
UNION ALL SELECT id,revision,'meeting','팀 회의',NULL,((e->>'start')::timestamptz AT TIME ZONE 'Asia/Seoul')::date,
 ((e->>'start')::timestamptz AT TIME ZONE 'Asia/Seoul')::time,k,'confirmed'
 FROM joseonbae.projects, LATERAL jsonb_each(state::jsonb->'team_meetings') entries(k,e) WHERE e->>'status'='confirmed'
UNION ALL SELECT id,revision,'presentation','구두 발표',NULL,(state::jsonb->'brief'->>'presentation_date')::date,NULL,NULL,'deadline'
 FROM joseonbae.projects WHERE state::jsonb->'brief'->>'presentation_date' IS NOT NULL
 AND (state::jsonb->'brief'->>'presentation_required')::boolean IS NOT FALSE;

CREATE OR REPLACE VIEW joseonbae.shared_work WITH (security_invoker=true) AS
SELECT id AS project_id, revision, k AS task_id, (w->>'version')::int AS version, w->>'summary' AS summary,
 w->'uses' AS reference_versions, w->>'target' AS deliverable, w->>'blocker' AS blocker, (w->>'shared_at')::timestamptz AS shared_at,
 state::jsonb->'alignment'->>'basis' AS shared_basis, state::jsonb->>'active_basis'=state::jsonb->'alignment'->>'basis' AS matches_plan
FROM joseonbae.projects, LATERAL jsonb_each(state::jsonb->'alignment'->'updates') AS entries(k,w);

CREATE OR REPLACE VIEW joseonbae.project_outputs WITH (security_invoker=true) AS
SELECT id AS project_id, revision, output_name, state::jsonb->'evidence'->>output_name AS evidence_url,
 state::jsonb->'evidence_paths'->>output_name AS team_path
FROM joseonbae.projects, LATERAL jsonb_array_elements_text(state::jsonb->'brief'->'deliverables') AS entries(output_name);

REVOKE ALL ON joseonbae.project_goals, joseonbae.team_members, joseonbae.team_ideas, joseonbae.meeting_minutes, joseonbae.meeting_actions, joseonbae.project_tasks, joseonbae.project_schedule, joseonbae.shared_work, joseonbae.project_outputs FROM PUBLIC;
GRANT SELECT ON joseonbae.project_goals, joseonbae.team_members, joseonbae.team_ideas, joseonbae.meeting_minutes, joseonbae.meeting_actions, joseonbae.project_tasks, joseonbae.project_schedule, joseonbae.shared_work, joseonbae.project_outputs TO jb_runtime;
