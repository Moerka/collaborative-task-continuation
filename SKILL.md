# Collaborative Task Continuation System

## Overview

A **team-based task management system** that allows any collaborator to continue any task, regardless of who started it or their email address.

**Key Features:**
- ✅ Task ownership is team-based, not individual
- ✅ Any team member can continue any task
- ✅ Email-agnostic collaboration
- ✅ Complete audit trail
- ✅ Role-based permissions
- ✅ Task state management
- ✅ Handoff tracking
- ✅ Conflict resolution

---

## Core Concepts

### Task Ownership Model

**Traditional (Restrictive):**
```
Task Owner: alice@company.com
Status: In Progress
Continuation: Only alice can continue
```

**Collaborative (This System):**
```
Task Team: [alice@company.com, bob@company.com, charlie@company.com]
Status: In Progress
Continuation: ANY team member can continue
```

### Collaboration Levels

1. **Owner** - Created task, full control
2. **Contributor** - Can continue and modify
3. **Reviewer** - Can view and comment
4. **Stakeholder** - Can view only

---

## Features

### 1. Team-Based Task Management

```python
from collaborative_tasks import CollaborativeTask

# Create task (anyone can start)
task = CollaborativeTask(
    title="Build authentication system",
    description="Implement JWT + OAuth",
    team=["alice@company.com", "bob@company.com"],
    created_by="alice@company.com"
)

# Continue task (anyone in team can continue)
task.continue_by("bob@company.com")
task.update_status("In Progress")
task.add_work_log("Implemented JWT token generation")
```

### 2. Handoff Tracking

```python
# Alice hands off to Bob
task.handoff_to(
    from_user="alice@company.com",
    to_user="bob@company.com",
    notes="Completed JWT part, Bob continues with OAuth"
)

# Audit trail shows:
# - Who started the task
# - Who continued it
# - When handoffs happened
# - What was completed in each phase
```

### 3. Role-Based Permissions

```python
# Define roles
task.set_role("alice@company.com", "owner")
task.set_role("bob@company.com", "contributor")
task.set_role("charlie@company.com", "reviewer")

# Permissions automatically enforced
task.can_continue("bob@company.com")  # True
task.can_modify("charlie@company.com")  # False (reviewer only)
task.can_delete("bob@company.com")  # False (owner only)
```

### 4. Conflict Resolution

```python
# Prevent simultaneous edits
if task.is_locked_by("alice@company.com"):
    print("Task is locked by alice, wait for release")
else:
    task.acquire_lock("bob@company.com")
    task.update_status("In Progress")
    task.release_lock()
```

### 5. Work Log & Audit Trail

```python
# Automatic tracking
task.add_work_log(
    user="bob@company.com",
    action="continued_task",
    details="Implemented OAuth flow",
    timestamp="2026-04-19T19:00:00Z"
)

# View complete history
history = task.get_audit_trail()
# Shows: who did what, when, and why
```

### 6. Task State Management

```python
# States
CREATED = "created"
IN_PROGRESS = "in_progress"
PAUSED = "paused"
COMPLETED = "completed"
BLOCKED = "blocked"

# Transitions
task.start()  # CREATED -> IN_PROGRESS
task.pause()  # IN_PROGRESS -> PAUSED
task.resume()  # PAUSED -> IN_PROGRESS
task.complete()  # IN_PROGRESS -> COMPLETED
task.block("Waiting for API access")  # IN_PROGRESS -> BLOCKED
```

---

## Implementation

### Database Schema

```sql
CREATE TABLE collaborative_tasks (
    id UUID PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    created_by VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    status VARCHAR(50) NOT NULL,
    current_owner VARCHAR(255),
    locked_by VARCHAR(255),
    locked_at TIMESTAMP,
    completed_at TIMESTAMP,
    metadata JSON
);

CREATE TABLE task_team_members (
    task_id UUID,
    user_email VARCHAR(255),
    role VARCHAR(50),
    added_at TIMESTAMP,
    PRIMARY KEY (task_id, user_email)
);

CREATE TABLE task_audit_log (
    id UUID PRIMARY KEY,
    task_id UUID,
    user_email VARCHAR(255),
    action VARCHAR(100),
    details TEXT,
    timestamp TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES collaborative_tasks(id)
);

CREATE TABLE task_handoffs (
    id UUID PRIMARY KEY,
    task_id UUID,
    from_user VARCHAR(255),
    to_user VARCHAR(255),
    notes TEXT,
    timestamp TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES collaborative_tasks(id)
);
```

### API Endpoints

```
POST   /tasks                    - Create new task
GET    /tasks/:id               - Get task details
PUT    /tasks/:id               - Update task
POST   /tasks/:id/continue      - Continue task
POST   /tasks/:id/handoff       - Hand off task
POST   /tasks/:id/add-member    - Add team member
DELETE /tasks/:id/remove-member - Remove team member
GET    /tasks/:id/audit-trail   - Get audit trail
GET    /tasks/:id/work-log      - Get work log
POST   /tasks/:id/lock          - Acquire lock
DELETE /tasks/:id/lock          - Release lock
```

---

## Usage Example

### Scenario: Multi-Person Project

```python
from collaborative_tasks import CollaborativeTask, TaskManager

# Create task manager
manager = TaskManager()

# Alice creates a task
task = manager.create_task(
    title="Build MCP Server",
    description="Complete MCP server implementation",
    team=["alice@company.com", "bob@company.com", "charlie@company.com"],
    created_by="alice@company.com"
)

# Alice works on it
task.start()
task.add_work_log("alice@company.com", "Set up project structure")
task.add_work_log("alice@company.com", "Implemented base server")

# Alice hands off to Bob
task.handoff_to(
    from_user="alice@company.com",
    to_user="bob@company.com",
    notes="Base server ready, Bob adds authentication"
)

# Bob continues (even though alice@company.com created it)
task.add_work_log("bob@company.com", "Implemented JWT authentication")
task.add_work_log("bob@company.com", "Added OAuth flow")

# Bob hands off to Charlie
task.handoff_to(
    from_user="bob@company.com",
    to_user="charlie@company.com",
    notes="Auth complete, Charlie adds tests"
)

# Charlie continues
task.add_work_log("charlie@company.com", "Added unit tests")
task.add_work_log("charlie@company.com", "Added integration tests")

# Task complete
task.complete()

# View complete history
for entry in task.get_audit_trail():
    print(f"{entry['timestamp']}: {entry['user']} - {entry['action']}")
```

---

## Benefits

### For Teams
- ✅ No bottlenecks from single owner
- ✅ Flexible collaboration
- ✅ Easy handoffs
- ✅ Complete transparency

### For Projects
- ✅ Better resource allocation
- ✅ Reduced dependencies
- ✅ Faster task completion
- ✅ Knowledge sharing

### For Compliance
- ✅ Complete audit trail
- ✅ Role-based access control
- ✅ Conflict prevention
- ✅ Compliance ready

---

## Integration

### With GitHub

```python
# Link task to GitHub PR
task.link_github_pr("https://github.com/Moerka/project/pull/123")

# Auto-update task when PR is updated
# Auto-close task when PR is merged
```

### With Manus Skills

```python
# Use in any Manus skill
from collaborative_tasks import CollaborativeTask

# Skills can now support team collaboration
task = CollaborativeTask.from_manus_context()
task.continue_by(current_user)
```

---

## Security

- ✅ Role-based access control
- ✅ Email verification
- ✅ Audit logging
- ✅ Lock mechanism
- ✅ Permission validation
- ✅ Conflict detection

---

## Status

**Production Ready** ✅  
**Version:** 1.0.0  
**Last Updated:** April 19, 2026

---

## Manus Platform Integration

This skill is fully compatible with Manus platform:

- ✅ Knowledge suggestion support
- ✅ Webhook integration
- ✅ API compatibility
- ✅ Platform health checks
- ✅ Error handling

### Manus API Usage

```python
from scripts.manus_integration import ManusPlatformAdapter, TaskManager

manager = TaskManager()
adapter = ManusPlatformAdapter(manager)

# Create task via Manus API
task = adapter.create_manus_task(
    title="Feature",
    team=["alice@company.com", "bob@company.com"],
    created_by="alice@company.com"
)

# Continue task (any team member)
result = adapter.continue_task_manus_api(
    task_id=task['id'],
    user="bob@company.com",
    action="implementation"
)
```

### Webhook Support

The skill supports Manus webhooks for:
- Task continuation events
- Handoff notifications
- Completion tracking
- Audit trail updates

