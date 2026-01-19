"""
Task registry for the simulator.

To add a new task:
1. Create tasks/my_task.py with MyTaskSimulator class
2. Add an entry to TASKS below
"""

from .info_promotion import InformationPromotionSimulator
from .info_fake import FakeNewsSimulator
from .delivery import DeliverySimulator


TASKS = {
    'info_promotion': {
        'name': 'Продвижение информации',
        'class': InformationPromotionSimulator,
        'description': 'Model of information spread with hype effect',
    },
    'info_fake': {
        'name': 'Пост-правда',
        'class': FakeNewsSimulator,
        'description': 'Model of fake news propagation',
    },
    'delivery': {
        'name': 'Интернет-магазин',
        'class': DeliverySimulator,
        'description': 'Supply chain model: orders, supplies, receipts',
    },
}


def get_task(task_id: str):
    """Get simulator class by task ID."""
    if task_id not in TASKS:
        raise ValueError(f"Unknown task: {task_id}. Available: {list(TASKS.keys())}")
    return TASKS[task_id]['class']


def list_tasks():
    """List available tasks."""
    return [
        {'id': tid, 'name': t['name'], 'description': t['description']}
        for tid, t in TASKS.items()
    ]
