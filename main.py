#!/usr/bin/env python3
"""
Entry point for the simulator.

Usage:
    python main.py                    # launch web interface
    python main.py web                # launch web interface
    python main.py run <task>         # run task in console
    python main.py list               # list tasks
    
Examples:
    python main.py run info_promotion
    python main.py run info_fake --domain-size 30
"""
import argparse
import sys

from tasks import TASKS, get_task, list_tasks


def cmd_web(args):
    """Launch web interface."""
    import webapp
    webapp.main()


def cmd_run(args):
    """Run task in console."""
    SimClass = get_task(args.task)
    
    sim = SimClass(domain_size=args.domain_size)
    result = sim.simulate(iterations=args.iterations)
    
    print(f"\nResult: {'OK' if result else 'FAILED'}")
    
    if args.render:
        sim.render_web(open_browser=True)
    
    return 0 if result else 1


def cmd_list(args):
    """List tasks."""
    print("Available tasks:\n")
    for task in list_tasks():
        print(f"  {task['id']:20} {task['name']}")
        print(f"  {'':20} {task['description']}\n")


def main():
    parser = argparse.ArgumentParser(
        description='',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    subparsers = parser.add_subparsers(dest='command')
    
    # web
    web_parser = subparsers.add_parser('web', help='Launch web interface')
    web_parser.set_defaults(func=cmd_web)
    
    # run
    run_parser = subparsers.add_parser('run', help='Run task')
    run_parser.add_argument('task', help='Task ID')
    run_parser.add_argument('--domain-size', type=int, default=20)
    run_parser.add_argument('--iterations', type=int, default=1)
    run_parser.add_argument('--render', action='store_true', help='Open diagram')
    run_parser.set_defaults(func=cmd_run)
    
    # list
    list_parser = subparsers.add_parser('list', help='List tasks')
    list_parser.set_defaults(func=cmd_list)
    
    args = parser.parse_args()
    
    if args.command is None:
        # Default — web interface
        cmd_web(args)
    else:
        return args.func(args)


if __name__ == '__main__':
    sys.exit(main() or 0)
