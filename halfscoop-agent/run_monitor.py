import sys
sys.argv = ['python', '-m', 'agent', 'monitor', '--limit', '5']
from agent.cli import main
main()