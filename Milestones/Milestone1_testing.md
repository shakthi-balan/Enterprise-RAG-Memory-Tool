Here are the steps to verify Milestone 1 end-to-end:                                      
                                                                                          
  1. Start the server                                                                       
                                                                                          
  cd backend                                                                                
  source .venv/bin/activate                                                                 
  uvicorn app.main:app --reload --port 8000

  You should see logs like:
  Starting Enterprise AI Memory Tool (env=development)
  Database initialised
  Uvicorn running on http://127.0.0.1:8000

  2. Test endpoints (Postman or curl)

  Root endpoint:
  GET http://localhost:8000/
  Expect: {"message": "Enterprise AI Memory Tool API", "version": "0.1.0"}

  Health check:
  GET http://localhost:8000/api/v1/health
  Expect:
  {
    "status": "healthy",
    "uptime_seconds": <number>,
    "components": {
      "database": "connected",
      "vector_store": "not_configured",
      "graph_db": "not_configured"
    }
  }

  Swagger docs:
  http://localhost:8000/docs
  Should render interactive API docs with both endpoints listed.

  3. Run the tests

  cd backend
  source .venv/bin/activate
  python -m pytest tests/ -v

  Expect: 2 passed

  4. Verify DB file created

  After starting the server, check that backend/app.db (SQLite file) was created. It will be
   empty until Milestone 2 adds models, but its existence confirms the async engine
  connected.

  5. Verify uploads directory

  Check that backend/uploads/ directory was auto-created on startup.

  ---
  That covers all Milestone 1 deliverables: app boots, config loads, DB connects, health
  check returns 200, CORS is active, logging outputs to stdout, and tests pass.
