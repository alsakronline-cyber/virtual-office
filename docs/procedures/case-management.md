# Client Case Management Procedure

## Version: 1.0
## Last Updated: 2026-11-23
## Owner: CEO Office

## 1. Purpose
Standardized procedure for managing client cases from intake through reporting, ensuring consistency, auditability, and CEO approval for all external actions.

## 2. Scope
Applies to all client cases managed by the Virtual Office, covering:
- Marketing campaigns
- AI/ML implementations
- Automation workflows
- Client system integrations

## 3. Definitions
- **Case ID**: Unique identifier (e.g., C001)
- **Intake**: Initial client contact and requirement gathering
- **CEO Approval**: Final human approval required for client-facing actions
- **GitHub Case**: Issue in GitHub repository with case-specific labels
- **n8n Workflow**: Automated workflow for task execution

## 4. Procedure

### 4.1 Case Intake
1. Client submits intake form via web form or email
2. Client Services verifies scope, budget, and timeline
3. Client Services creates GitHub Issue with:
   - Case ID (auto-generated)
   - Client name, contact, budget
   - Scope, timeline, and deliverables
4. Case status: "Intake Pending"
5. CEO approval required for budget over $5K or strategic changes

### 4.2 Research Phase
1. Research Team receives GitHub Issue via webhook
2. Conducts market analysis, competitor benchmarking, and AI tool assessment
3. Documents findings in GitHub Issue comments
4. Status changes to "Research Completed"
5. Strategy Team reviews findings and approves strategy

### 4.3 Strategy Development
1. Strategy Team creates strategy document in GitHub Issues
2. CEO reviews and approves strategy
3. Strategy status changes to "Approved"
4. Project Coordinator breaks strategy into tasks

### 4.4 Task Planning & Assignment
1. Project Coordinator creates task plan in GitHub Issues
2. Tasks assigned to specialist teams
3. Task statuses updated in GitHub Issues
4. Daily status sync at 09:00 UTC

### 4.5 Draft Creation
1. Content Team creates draft in GitHub Issues
2. Draft reviewed by QA Specialist
3. Draft status changes to "Ready for Review"
4. CEO approval required before client delivery

### 4.6 Quality Assurance
1. QA Specialist reviews draft against checklist
2. Issues logged in GitHub Issues comments
3. QA status changes to "Approved" or "Needs Revision"
4. CEO approval required for client delivery

### 4.7 Analytics & Reporting
1. Analytics Team tracks KPIs in GitHub Issues
2. Analytics Team creates final report in GitHub Issues
3. CEO approves final report
4. Report delivered to client via approved channel

### 4.8 Case Closure
1. CEO approves final report
2. Case status changes to "Closed"
3. All documentation archived in GitHub Issue
4. Case data archived to secure storage

## 5. Approval Process
1. All client-facing actions require CEO approval via GitHub Issues
2. Approval queue managed by n8n workflow
3. CEO receives Telegram/WA notification for all approval requests
4. CEO approves or rejects via GitHub Issue comments
5. Approval Timeline: 48 hours maximum
6. Escalation: Unresolved approvals escalate to CEO after 48 hours

## 6. Tools Used
- GitHub Issues (case tracking)
- n8n workflows (task execution)
- GitHub Actions (daily reports)
- Telegram/WA (CEO notifications)
- GitHub Issues labels for status tracking

## 7. Case Status Labels
- `intake` - Case being processed
- `research` - Research phase active
- `strategy` - Strategy document created
- `planning` - Task planning in progress
- `draft` - Draft creation in progress
- `qa` - Quality assurance in progress
- `analytics` - Analytics in progress
- `reporting` - Final report creation
- `closed` - Case completed

## 8. Escalation Protocol
1. Specialist → Function Manager → CEO
2. CEO approval required for all client-facing actions
3. Emergency stop available via n8n webhook `/emergency-stop`

## 9. Documentation Requirements
- All case communications documented in GitHub Issues
- All approvals documented with timestamp and rationale
- All approvals require CEO signature (digital)
- All case data archived for 3 years minimum
