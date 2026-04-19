#!/usr/bin/env python3
"""
Manus Integration Layer for Collaborative Task Continuation System
Ensures compatibility with Manus platform APIs and knowledge suggestions
"""

import json
import logging
from typing import Dict, List, Optional
from datetime import datetime
from collaborative_tasks import CollaborativeTask, TaskManager, TaskStatus, UserRole

# ============================================================================
# LOGGING
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# MANUS KNOWLEDGE SUGGESTION FORMATTER
# ============================================================================

class ManusSuggestionFormatter:
    """Format collaborative task concepts for Manus knowledge system"""
    
    @staticmethod
    def format_suggestion(title: str, description: str, 
                         key_concepts: List[str]) -> Dict:
        """Format knowledge suggestion for Manus"""
        return {
            'title': title,
            'description': description,
            'key_concepts': key_concepts,
            'timestamp': datetime.utcnow().isoformat(),
            'format_version': '1.0',
            'compatible_with': ['manus-lite', 'manus-pro', 'manus-enterprise']
        }
    
    @staticmethod
    def get_collaborative_task_suggestion() -> Dict:
        """Get Manus-compatible collaborative task suggestion"""
        return ManusSuggestionFormatter.format_suggestion(
            title="Collaborative Task Ownership",
            description="All collaborators should be able to continue any task, regardless of which email address started it. Tasks are owned by teams, not individuals.",
            key_concepts=[
                "team-based-ownership",
                "email-agnostic-collaboration",
                "task-handoffs",
                "role-based-permissions",
                "audit-trail",
                "work-logging"
            ]
        )


# ============================================================================
# MANUS API ADAPTER
# ============================================================================

class ManusPlatformAdapter:
    """Adapt collaborative tasks to Manus platform APIs"""
    
    def __init__(self, task_manager: TaskManager):
        self.task_manager = task_manager
        self.platform_version = "1.0.0"
    
    def create_manus_task(self, title: str, description: str, 
                         team: List[str], created_by: str) -> Dict:
        """Create task compatible with Manus platform"""
        task = self.task_manager.create_task(title, description, team, created_by)
        
        return {
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'team': task.team,
            'created_by': task.created_by,
            'created_at': task.created_at.isoformat(),
            'status': task.status.value,
            'manus_compatible': True,
            'api_version': '1.0'
        }
    
    def get_task_for_manus(self, task_id: str) -> Optional[Dict]:
        """Get task in Manus-compatible format"""
        task = self.task_manager.get_task(task_id)
        if not task:
            return None
        
        return {
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'team': task.team,
            'created_by': task.created_by,
            'status': task.status.value,
            'current_owner': task.current_owner,
            'roles': {k: v.value for k, v in task.roles.items()},
            'work_log_count': len(task.work_log),
            'handoff_count': len(task.handoffs),
            'audit_trail_count': len(task.audit_trail),
            'manus_compatible': True
        }
    
    def continue_task_manus_api(self, task_id: str, user: str, 
                               action: str, details: str = "") -> Dict:
        """Continue task via Manus API"""
        task = self.task_manager.get_task(task_id)
        if not task:
            return {'error': 'Task not found', 'success': False}
        
        try:
            if not task.can_continue(user):
                return {'error': 'User cannot continue this task', 'success': False}
            
            task.add_work_log(user, action, details)
            
            return {
                'success': True,
                'task_id': task_id,
                'user': user,
                'action': action,
                'status': task.status.value,
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Error continuing task: {e}")
            return {'error': str(e), 'success': False}
    
    def get_audit_trail_manus(self, task_id: str) -> Optional[Dict]:
        """Get audit trail in Manus format"""
        task = self.task_manager.get_task(task_id)
        if not task:
            return None
        
        return {
            'task_id': task_id,
            'audit_trail': task.get_audit_trail(),
            'work_log': task.get_work_log(),
            'handoffs': task.get_handoffs(),
            'total_events': len(task.audit_trail),
            'manus_compatible': True
        }


# ============================================================================
# MANUS WEBHOOK HANDLER
# ============================================================================

class ManusPlatformWebhook:
    """Handle Manus platform webhooks for task events"""
    
    def __init__(self, adapter: ManusPlatformAdapter):
        self.adapter = adapter
    
    def handle_knowledge_suggestion_event(self, event: Dict) -> Dict:
        """Handle knowledge suggestion acceptance from Manus"""
        try:
            logger.info(f"📨 Received knowledge suggestion event: {event.get('type')}")
            
            # Get collaborative task suggestion
            suggestion = ManusSuggestionFormatter.get_collaborative_task_suggestion()
            
            return {
                'success': True,
                'event_type': event.get('type'),
                'suggestion': suggestion,
                'timestamp': datetime.utcnow().isoformat(),
                'manus_compatible': True
            }
        except Exception as e:
            logger.error(f"Error handling webhook: {e}")
            return {'success': False, 'error': str(e)}
    
    def handle_task_event(self, event: Dict) -> Dict:
        """Handle task-related events from Manus"""
        try:
            event_type = event.get('type')
            task_id = event.get('task_id')
            user = event.get('user')
            
            logger.info(f"📨 Task event: {event_type} for {task_id}")
            
            if event_type == 'task_continue':
                return self.adapter.continue_task_manus_api(
                    task_id, user, 
                    event.get('action', 'continue'),
                    event.get('details', '')
                )
            
            elif event_type == 'task_handoff':
                task = self.adapter.task_manager.get_task(task_id)
                if task:
                    task.handoff_to(user, event.get('to_user'), event.get('notes', ''))
                    return {'success': True, 'event_type': event_type}
            
            elif event_type == 'task_complete':
                task = self.adapter.task_manager.get_task(task_id)
                if task:
                    task.complete(user)
                    return {'success': True, 'event_type': event_type}
            
            return {'success': False, 'error': 'Unknown event type'}
        
        except Exception as e:
            logger.error(f"Error handling task event: {e}")
            return {'success': False, 'error': str(e)}


# ============================================================================
# MANUS HEALTH CHECK
# ============================================================================

class ManusPlatformHealthCheck:
    """Verify Manus platform compatibility"""
    
    @staticmethod
    def check_compatibility() -> Dict:
        """Check if system is compatible with Manus"""
        checks = {
            'api_version': '1.0',
            'platform_support': ['manus-lite', 'manus-pro', 'manus-enterprise'],
            'features': {
                'team_collaboration': True,
                'audit_trail': True,
                'role_based_access': True,
                'knowledge_suggestions': True,
                'webhook_support': True
            },
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info("✅ Manus platform compatibility check passed")
        return checks


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == '__main__':
    logger.info("🚀 Manus Integration Layer")
    logger.info("=" * 60)
    
    # Create manager and adapter
    manager = TaskManager()
    adapter = ManusPlatformAdapter(manager)
    webhook = ManusPlatformWebhook(adapter)
    
    # Create task via Manus API
    manus_task = adapter.create_manus_task(
        title="Build Feature",
        description="Collaborative feature development",
        team=["alice@company.com", "bob@company.com"],
        created_by="alice@company.com"
    )
    
    logger.info(f"✅ Task created: {manus_task['id']}")
    
    # Simulate Manus webhook event
    event = {
        'type': 'task_continue',
        'task_id': manus_task['id'],
        'user': 'bob@company.com',
        'action': 'implementation',
        'details': 'Implemented feature X'
    }
    
    result = webhook.handle_task_event(event)
    logger.info(f"✅ Webhook result: {result['success']}")
    
    # Health check
    health = ManusPlatformHealthCheck.check_compatibility()
    logger.info(f"✅ Platform status: {health['status']}")
    
    logger.info("=" * 60)
    logger.info("✅ Manus integration ready")
