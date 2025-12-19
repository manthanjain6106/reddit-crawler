import os
import sys
# Ensure project root (parent of scripts/) is on sys.path
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
os.environ['APIFY_TOKEN'] = 'dummy'
from app.core.config import settings
print('OK', settings.APIFY_ACTOR)
