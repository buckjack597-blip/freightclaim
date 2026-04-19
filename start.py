import os
import json

# If running on Render, write credential files from environment variables
if os.environ.get('GOOGLE_CREDENTIALS'):
    print("Running on Render - loading credentials from environment...")
    
    with open('credentials.json', 'w') as f:
        f.write(os.environ.get('GOOGLE_CREDENTIALS'))
    
    with open('token.json', 'w') as f:
        f.write(os.environ.get('GOOGLE_TOKEN'))
    
    print("Credentials written successfully")

# Now start the main scheduler
from scheduler import run_forever
run_forever()