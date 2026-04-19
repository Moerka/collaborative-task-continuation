#!/usr/bin/env python3
"""
Collaborative Task Continuation System
Allows any team member to continue any task, regardless of who started it
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from enum import Enum
import logging

# ============================================================================
# LOGGING
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class TaskStatus(Enum):
    """Task status states"""
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class UserRole(Enum):
    """User roles in a task"""
    OWNER = "owner"
    CONTRIBUTOR = "contributor"
    REVIEWER = "reviewer"
    STAKEHOLDER = "stakeholder"


# ============================================================================
# COLLABORATIVE TASK
# ============================================================================

class CollaborativeTask:
    """Team-based task that any member can continue"""
    
    def __init__(self, title: str, description: str, team: List[str], 
                 created_by: str, task_id: Optional[str] = None):
        self.id = task_id or str(uuid.uuid4())
        self.title = title
        self.description = description
        self.team = team
        self.created_by = created_by
        self.created_at = datetime.utcnow()
        self.status = TaskStatus.CREATED
        self.current_owner = created_by
        self.locked_by = None
        self.locked_at = None
        self.completed_at = None
        
        # Initialize roles
        self.roles = {created_by: UserRole.OWNER}
        for member in team:
            if member != created_by:
                self.roles[member] = UserRole.CONTRIBUTOR
        
        # Tracking
        self.audit_trail = []
        self.work_log = []
        self.handoffs = []
        
        # Log creation
        self._log_audit("task_created", f"Task created by {created_by}")
    
    def _log_audit(self, action: str, details: str, user: str = "system"):
        """Log audit event"""
        event = {
            'timestamp': datetime.utcnow().isoformat(),
            'user': user,
            'action': action,
            'details': details
        }
        self.audit_trail.append(event)
        logger.info(f"📋 Audit: {action} - {details}")
    
    def add_work_log(self, user: str, action: str, details: str = ""):
        """Add entry to work log"""
        if not self.can_continue(user):
            raise PermissionError(f"{user} cannot continue this task")
        
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'user': user,
            'action': action,
            'details': details
        }
        self.work_log.append(entry)
        self._log_audit(action, details, user)
        logger.info(f"✅ Work logged by {user}: {action}")
    
    def can_continue(self, user: str) -> bool:
        """Check if user can continue task"""
        if user not in self.team:
            return False
        
        role = self.roles.get(user)
        if role in [UserRole.OWNER, UserRole.CONTRIBUTOR]:
            return True
        
        return False
    
    def can_modify(self, user: str) -> bool:
        """Check if user can modify task"""
        if user not in self.team:
            return False
        
        role = self.roles.get(user)
        if role in [UserRole.OWNER, UserRole.CONTRIBUTOR]:
            return True
        
        return False
    
    def can_delete(self, user: str) -> bool:
        """Check if user can delete task"""
        return self.roles.get(user) == UserRole.OWNER
    
    def acquire_lock(self, user: str) -> bool:
        """Acquire lock on task"""
        if not self.can_continue(user):
            raise PermissionError(f"{user} cannot lock this task")
        
        if self.locked_by and self.locked_by != user:
            elapsed = (datetime.utcnow() - self.locked_at).total_seconds()
            if elapsed < 3600:  # 1 hour timeout
                logger.warning(f"⚠️ Task locked by {self.locked_by}")
                return False
        
        self.locked_by = user
        self.locked_at = datetime.utcnow()
        self._log_audit("task_locked", f"Locked by {user}", user)
        logger.info(f"🔒 Task locked by {user}")
        return True
    
    def release_lock(self, user: str = None):
        """Release lock on task"""
        if user and self.locked_by != user:
            raise PermissionError(f"Only {self.locked_by} can release the lock")
        
        self.locked_by = None
        self.locked_at = None
        self._log_audit("task_unlocked", "Lock released", user or "system")
        logger.info(f"🔓 Task unlocked")
    
    def start(self, user: str = None):
        """Start task"""
        if user and not self.can_continue(user):
            raise PermissionError(f"{user} cannot start this task")
        
        if self.status != TaskStatus.CREATED:
            raise ValueError(f"Cannot start task in {self.status.value} state")
        
        self.status = TaskStatus.IN_PROGRESS
        self._log_audit("task_started", "Task started", user or "system")
        logger.info(f"▶️ Task started")
    
    def pause(self, user: str, reason: str = ""):
        """Pause task"""
        if not self.can_continue(user):
            raise PermissionError(f"{user} cannot pause this task")
        
        if self.status != TaskStatus.IN_PROGRESS:
            raise ValueError(f"Cannot pause task in {self.status.value} state")
        
        self.status = TaskStatus.PAUSED
        self._log_audit("task_paused", f"Paused by {user}: {reason}", user)
        logger.info(f"⏸️ Task paused")
    
    def resume(self, user: str):
        """Resume task"""
        if not self.can_continue(user):
            raise PermissionError(f"{user} cannot resume this task")
        
        if self.status != TaskStatus.PAUSED:
            raise ValueError(f"Cannot resume task in {self.status.value} state")
        
        self.status = TaskStatus.IN_PROGRESS
        self._log_audit("task_resumed", f"Resumed by {user}", user)
        logger.info(f"▶️ Task resumed")
    
    def block(self, user: str, reason: str):
        """Block task"""
        if not self.can_continue(user):
            raise PermissionError(f"{user} cannot block this task")
        
        self.status = TaskStatus.BLOCKED
        self._log_audit("task_blocked", f"Blocked by {user}: {reason}", user)
        logger.info(f"🚫 Task blocked: {reason}")
    
    def unblock(self, user: str):
        """Unblock task"""
        if self.roles.get(user) != UserRole.OWNER:
            raise PermissionError(f"Only owner can unblock task")
        
        self.status = TaskStatus.IN_PROGRESS
        self._log_audit("task_unblocked", f"Unblocked by {user}", user)
        logger.info(f"✅ Task unblocked")
    
    def complete(self, user: str = None):
        """Complete task"""
        if user and not self.can_continue(user):
            raise PermissionError(f"{user} cannot complete this task")
        
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self._log_audit("task_completed", "Task completed", user or "system")
        logger.info(f"✅ Task completed")
    
    def handoff_to(self, from_user: str, to_user: str, notes: str = ""):
        """Hand off task to another team member"""
        if not self.can_continue(from_user):
            raise PermissionError(f"{from_user} cannot handoff this task")
        
        if to_user not in self.team:
            raise ValueError(f"{to_user} is not a team member")
        
        handoff = {
            'timestamp': datetime.utcnow().isoformat(),
            'from_user': from_user,
            'to_user': to_user,
            'notes': notes
        }
        self.handoffs.append(handoff)
        self.current_owner = to_user
        
        self._log_audit("task_handoff", 
                       f"Handed off from {from_user} to {to_user}: {notes}",
                       from_user)
        logger.info(f"🤝 Task handed off from {from_user} to {to_user}")
    
    def add_team_member(self, user: str, role: UserRole, added_by: str):
        """Add team member"""
        if self.roles.get(added_by) != UserRole.OWNER:
            raise PermissionError(f"Only owner can add team members")
        
        self.team.append(user)
        self.roles[user] = role
        self._log_audit("team_member_added", f"Added {user} as {role.value}", added_by)
        logger.info(f"👤 Added {user} to team")
    
    def remove_team_member(self, user: str, removed_by: str):
        """Remove team member"""
        if self.roles.get(removed_by) != UserRole.OWNER:
            raise PermissionError(f"Only owner can remove team members")
        
        if user == self.created_by:
            raise ValueError("Cannot remove task creator")
        
        self.team.remove(user)
        del self.roles[user]
        self._log_audit("team_member_removed", f"Removed {user}", removed_by)
        logger.info(f"👤 Removed {user} from team")
    
    def set_role(self, user: str, role: UserRole, set_by: str):
        """Set user role"""
        if self.roles.get(set_by) != UserRole.OWNER:
            raise PermissionError(f"Only owner can set roles")
        
        if user not in self.team:
            raise ValueError(f"{user} is not a team member")
        
        self.roles[user] = role
        self._log_audit("role_changed", f"Set {user} role to {role.value}", set_by)
        logger.info(f"👤 Set {user} role to {role.value}")
    
    def get_audit_trail(self) -> List[Dict]:
        """Get complete audit trail"""
        return self.audit_trail.copy()
    
    def get_work_log(self) -> List[Dict]:
        """Get work log"""
        return self.work_log.copy()
    
    def get_handoffs(self) -> List[Dict]:
        """Get handoff history"""
        return self.handoffs.copy()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'status': self.status.value,
            'current_owner': self.current_owner,
            'team': self.team,
            'roles': {k: v.value for k, v in self.roles.items()},
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'audit_trail': self.audit_trail,
            'work_log': self.work_log,
            'handoffs': self.handoffs
        }


# ============================================================================
# TASK MANAGER
# ============================================================================

class TaskManager:
    """Manage collaborative tasks"""
    
    def __init__(self):
        self.tasks = {}
    
    def create_task(self, title: str, description: str, team: List[str],
                   created_by: str) -> CollaborativeTask:
        """Create new task"""
        task = CollaborativeTask(title, description, team, created_by)
        self.tasks[task.id] = task
        logger.info(f"✅ Task created: {task.id}")
        return task
    
    def get_task(self, task_id: str) -> Optional[CollaborativeTask]:
        """Get task by ID"""
        return self.tasks.get(task_id)
    
    def list_tasks_for_user(self, user: str) -> List[CollaborativeTask]:
        """List all tasks for a user"""
        return [task for task in self.tasks.values() if user in task.team]
    
    def delete_task(self, task_id: str, user: str):
        """Delete task"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        if not task.can_delete(user):
            raise PermissionError(f"{user} cannot delete this task")
        
        del self.tasks[task_id]
        logger.info(f"✅ Task deleted: {task_id}")


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == '__main__':
    logger.info("🚀 Collaborative Task Continuation System")
    logger.info("=" * 60)
    
    # Create task manager
    manager = TaskManager()
    
    # Create task
    task = manager.create_task(
        title="Build MCP Server",
        description="Complete MCP server implementation",
        team=["alice@company.com", "bob@company.com", "charlie@company.com"],
        created_by="alice@company.com"
    )
    
    # Alice starts and works
    task.start("alice@company.com")
    task.add_work_log("alice@company.com", "setup", "Set up project structure")
    task.add_work_log("alice@company.com", "base_server", "Implemented base server")
    
    # Alice hands off to Bob
    task.handoff_to("alice@company.com", "bob@company.com", "Base server ready")
    
    # Bob continues (even though alice created it!)
    task.add_work_log("bob@company.com", "auth", "Implemented JWT authentication")
    task.add_work_log("bob@company.com", "oauth", "Added OAuth flow")
    
    # Bob hands off to Charlie
    task.handoff_to("bob@company.com", "charlie@company.com", "Auth complete")
    
    # Charlie continues
    task.add_work_log("charlie@company.com", "tests", "Added unit tests")
    task.add_work_log("charlie@company.com", "integration", "Added integration tests")
    
    # Complete
    task.complete("charlie@company.com")
    
    # Show results
    logger.info("=" * 60)
    logger.info(f"✅ Task Status: {task.status.value}")
    logger.info(f"✅ Team Members: {', '.join(task.team)}")
    logger.info(f"✅ Handoffs: {len(task.handoffs)}")
    logger.info(f"✅ Work Log Entries: {len(task.work_log)}")
    logger.info("=" * 60)
    logger.info("✅ System ready for production use")
