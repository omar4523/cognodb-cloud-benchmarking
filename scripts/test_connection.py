import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load .env file
load_dotenv()

COGNODB_URI = os.getenv("COGNODB_URI")
COGNODB_USER = os.getenv("COGNODB_USER", "cognodb")
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD")

def test_cognodb():
    print(f"Connecting to CognoDB at: {COGNODB_URI}...")
    if not COGNODB_URI or not COGNODB_PASSWORD:
        print("ERROR: COGNODB_URI or COGNODB_PASSWORD not found in .env file!")
        return

    try:
        with GraphDatabase.driver(COGNODB_URI, auth=(COGNODB_USER, COGNODB_PASSWORD)) as driver:
            driver.verify_connectivity()
            print("Driver connected successfully! Verifying session...")
            
            with driver.session() as session:
                result = session.run("RETURN 'Hello from CognoDB Cloud!' AS greeting, 1 + 1 AS test_math")
                record = result.single()
                print("Query Executed Successfully:")
                print(f" - Greeting: {record['greeting']}")
                print(f" - Test Calculation (1+1): {record['test_math']}")
                print("\n[SUCCESS] CognoDB Cloud is connected and responsive!")
    except Exception as e:
        print(f"\n[ERROR] Failed to connect to CognoDB Cloud: {e}")

if __name__ == "__main__":
    test_cognodb()
