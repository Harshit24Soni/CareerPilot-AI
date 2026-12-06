# CAREERPILOT AI — OPENAPI DOCUMENTATION (AUTO-EXPORTED)

Generated directly from FastAPI `app.openapi()` (`P1-03` + `P1-04` integrated).

## Registered Endpoints
- `/api/v1/auth/login`
- `/api/v1/auth/logout`
- `/api/v1/auth/session`
- `/api/v1/candidate/achievements`
- `/api/v1/candidate/achievements/{achievement_id}`
- `/api/v1/candidate/availability`
- `/api/v1/candidate/availability/{item_id}`
- `/api/v1/candidate/certifications`
- `/api/v1/candidate/certifications/{item_id}`
- `/api/v1/candidate/education`
- `/api/v1/candidate/education/{item_id}`
- `/api/v1/candidate/experience`
- `/api/v1/candidate/experience/{item_id}`
- `/api/v1/candidate/preferences`
- `/api/v1/candidate/preferences/unverify`
- `/api/v1/candidate/preferences/verify`
- `/api/v1/candidate/profile`
- `/api/v1/candidate/profile/unverify`
- `/api/v1/candidate/profile/verify`
- `/api/v1/candidate/projects`
- `/api/v1/candidate/projects/{item_id}`
- `/api/v1/candidate/skills`
- `/api/v1/candidate/skills/{item_id}`
- `/api/v1/candidate/{section}/{item_id}/unverify`
- `/api/v1/candidate/{section}/{item_id}/verify`
- `/api/v1/health`
- `/api/v1/health/ready`
- `/api/v1/resumes`
- `/api/v1/resumes/upload`
- `/api/v1/resumes/{resume_id}`
- `/api/v1/resumes/{resume_id}/archive`
- `/api/v1/resumes/{resume_id}/download`
- `/api/v1/resumes/{resume_id}/set-master`
- `/api/v1/settings`

## OpenAPI 3.1 Specification

```json
{
  "openapi": "3.1.0",
  "info": {
    "title": "CareerPilot AI API",
    "version": "0.1.0"
  },
  "paths": {
    "/api/v1/health": {
      "get": {
        "tags": [
          "health"
        ],
        "summary": "Get Liveness",
        "description": "Return immediate liveness status without external I/O.",
        "operationId": "get_liveness_api_v1_health_get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HealthResponse"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/health/ready": {
      "get": {
        "tags": [
          "health"
        ],
        "summary": "Get Readiness",
        "description": "Check PostgreSQL 18 connectivity, scheduler mode, and AI provider readiness.",
        "operationId": "get_readiness_api_v1_health_ready_get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ReadinessResponse"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/auth/login": {
      "post": {
        "tags": [
          "auth"
        ],
        "summary": "Login",
        "description": "Authenticate single user via passphrase or API token and optionally set cookie.",
        "operationId": "login_api_v1_auth_login_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AuthLoginRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthLoginResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/auth/logout": {
      "post": {
        "tags": [
          "auth"
        ],
        "summary": "Logout",
        "description": "Clear the signed `cp_session` HTTP-only cookie.",
        "operationId": "logout_api_v1_auth_logout_post",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthLogoutResponse"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/auth/session": {
      "get": {
        "tags": [
          "auth"
        ],
        "summary": "Get Session",
        "description": "Inspect current authentication state without failing unauthenticated callers.",
        "operationId": "get_session_api_v1_auth_session_get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/settings": {
      "get": {
        "tags": [
          "settings"
        ],
        "summary": "Get System Settings",
        "description": "Return canonical settings bundle (protected by single-user authentication).",
        "operationId": "get_system_settings_api_v1_settings_get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/SystemSettingsBundleResponse"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/profile": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "Get Profile",
        "description": "Fetch master candidate profile, seeding non-fabricated baseline if absent.",
        "operationId": "get_profile_api_v1_candidate_profile_get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateProfileResponse"
                }
              }
            }
          }
        }
      },
      "put": {
        "tags": [
          "candidate"
        ],
        "summary": "Upsert Profile",
        "description": "Create or update master candidate profile (resets verification on content edits).",
        "operationId": "upsert_profile_api_v1_candidate_profile_put",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateProfileUpsertRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateProfileResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/profile/verify": {
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Verify Profile",
        "description": "Explicitly verify (or toggle verification of) the master candidate profile.",
        "operationId": "verify_profile_api_v1_candidate_profile_verify_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "anyOf": [
                  {
                    "$ref": "#/components/schemas/VerifyRequest"
                  },
                  {
                    "type": "null"
                  }
                ],
                "title": "Payload"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/VerificationStatusResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/profile/unverify": {
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Unverify Profile",
        "description": "Explicitly unverify the master candidate profile.",
        "operationId": "unverify_profile_api_v1_candidate_profile_unverify_post",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/VerificationStatusResponse"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/preferences": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "Get Preferences",
        "description": "Fetch 1:1 candidate role, location, PPO, and window preferences.",
        "operationId": "get_preferences_api_v1_candidate_preferences_get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidatePreferencesResponse"
                }
              }
            }
          }
        }
      },
      "put": {
        "tags": [
          "candidate"
        ],
        "summary": "Upsert Preferences",
        "description": "Create or update 1:1 candidate preferences (resets verification on content edits).",
        "operationId": "upsert_preferences_api_v1_candidate_preferences_put",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidatePreferencesUpsertRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidatePreferencesResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/preferences/verify": {
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Verify Preferences",
        "description": "Explicitly verify (or toggle verification of) candidate preferences.",
        "operationId": "verify_preferences_api_v1_candidate_preferences_verify_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "anyOf": [
                  {
                    "$ref": "#/components/schemas/VerifyRequest"
                  },
                  {
                    "type": "null"
                  }
                ],
                "title": "Payload"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/VerificationStatusResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/preferences/unverify": {
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Unverify Preferences",
        "description": "Explicitly unverify candidate preferences.",
        "operationId": "unverify_preferences_api_v1_candidate_preferences_unverify_post",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/VerificationStatusResponse"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/availability": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "List Availability",
        "description": "List candidate availability and exam blackout windows.",
        "operationId": "list_availability_api_v1_candidate_availability_get",
        "parameters": [
          {
            "name": "is_verified",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Is Verified"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/CandidateAvailabilityResponse"
                  },
                  "title": "Response List Availability Api V1 Candidate Availability Get"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Create Availability",
        "description": "Create an unverified `USER_ENTERED` availability or blackout window.",
        "operationId": "create_availability_api_v1_candidate_availability_post",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateAvailabilityCreateRequest"
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateAvailabilityResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/availability/{item_id}": {
      "patch": {
        "tags": [
          "candidate"
        ],
        "summary": "Update Availability",
        "description": "Update an owned availability window (resets verification on content edits).",
        "operationId": "update_availability_api_v1_candidate_availability__item_id__patch",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateAvailabilityUpdateRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateAvailabilityResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "candidate"
        ],
        "summary": "Delete Availability",
        "description": "Delete an owned availability window.",
        "operationId": "delete_availability_api_v1_candidate_availability__item_id__delete",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/skills": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "List Skills",
        "description": "List candidate skills.",
        "operationId": "list_skills_api_v1_candidate_skills_get",
        "parameters": [
          {
            "name": "is_verified",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Is Verified"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/CandidateSkillResponse"
                  },
                  "title": "Response List Skills Api V1 Candidate Skills Get"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Create Skill",
        "description": "Create a deduplicated unverified `USER_ENTERED` skill.",
        "operationId": "create_skill_api_v1_candidate_skills_post",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateSkillCreateRequest"
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateSkillResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/skills/{item_id}": {
      "patch": {
        "tags": [
          "candidate"
        ],
        "summary": "Update Skill",
        "description": "Update an owned skill (resets verification on content edits).",
        "operationId": "update_skill_api_v1_candidate_skills__item_id__patch",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateSkillUpdateRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateSkillResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "candidate"
        ],
        "summary": "Delete Skill",
        "description": "Delete an owned skill.",
        "operationId": "delete_skill_api_v1_candidate_skills__item_id__delete",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/projects": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "List Projects",
        "description": "List candidate projects.",
        "operationId": "list_projects_api_v1_candidate_projects_get",
        "parameters": [
          {
            "name": "is_verified",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Is Verified"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/CandidateProjectResponse"
                  },
                  "title": "Response List Projects Api V1 Candidate Projects Get"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Create Project",
        "description": "Create an unverified `USER_ENTERED` project.",
        "operationId": "create_project_api_v1_candidate_projects_post",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateProjectCreateRequest"
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateProjectResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/projects/{item_id}": {
      "patch": {
        "tags": [
          "candidate"
        ],
        "summary": "Update Project",
        "description": "Update an owned project (resets verification on content edits).",
        "operationId": "update_project_api_v1_candidate_projects__item_id__patch",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateProjectUpdateRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateProjectResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "candidate"
        ],
        "summary": "Delete Project",
        "description": "Delete an owned project.",
        "operationId": "delete_project_api_v1_candidate_projects__item_id__delete",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/education": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "List Education",
        "description": "List candidate education records.",
        "operationId": "list_education_api_v1_candidate_education_get",
        "parameters": [
          {
            "name": "is_verified",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Is Verified"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/CandidateEducationResponse"
                  },
                  "title": "Response List Education Api V1 Candidate Education Get"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Create Education",
        "description": "Create an unverified `USER_ENTERED` education record.",
        "operationId": "create_education_api_v1_candidate_education_post",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateEducationCreateRequest"
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateEducationResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/education/{item_id}": {
      "patch": {
        "tags": [
          "candidate"
        ],
        "summary": "Update Education",
        "description": "Update an owned education record (resets verification on content edits).",
        "operationId": "update_education_api_v1_candidate_education__item_id__patch",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateEducationUpdateRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateEducationResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "candidate"
        ],
        "summary": "Delete Education",
        "description": "Delete an owned education record.",
        "operationId": "delete_education_api_v1_candidate_education__item_id__delete",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/experience": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "List Experience",
        "description": "List candidate experience records.",
        "operationId": "list_experience_api_v1_candidate_experience_get",
        "parameters": [
          {
            "name": "is_verified",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Is Verified"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/CandidateExperienceResponse"
                  },
                  "title": "Response List Experience Api V1 Candidate Experience Get"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Create Experience",
        "description": "Create an unverified `USER_ENTERED` experience record.",
        "operationId": "create_experience_api_v1_candidate_experience_post",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateExperienceCreateRequest"
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateExperienceResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/experience/{item_id}": {
      "patch": {
        "tags": [
          "candidate"
        ],
        "summary": "Update Experience",
        "description": "Update an owned experience record (resets verification on content edits).",
        "operationId": "update_experience_api_v1_candidate_experience__item_id__patch",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateExperienceUpdateRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateExperienceResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "candidate"
        ],
        "summary": "Delete Experience",
        "description": "Delete an owned experience record.",
        "operationId": "delete_experience_api_v1_candidate_experience__item_id__delete",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/certifications": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "List Certifications",
        "description": "List candidate certifications.",
        "operationId": "list_certifications_api_v1_candidate_certifications_get",
        "parameters": [
          {
            "name": "is_verified",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Is Verified"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/CandidateCertificationResponse"
                  },
                  "title": "Response List Certifications Api V1 Candidate Certifications Get"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Create Certification",
        "description": "Create an unverified `USER_ENTERED` certification.",
        "operationId": "create_certification_api_v1_candidate_certifications_post",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateCertificationCreateRequest"
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateCertificationResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/certifications/{item_id}": {
      "patch": {
        "tags": [
          "candidate"
        ],
        "summary": "Update Certification",
        "description": "Update an owned certification (resets verification on content edits).",
        "operationId": "update_certification_api_v1_candidate_certifications__item_id__patch",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateCertificationUpdateRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateCertificationResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "candidate"
        ],
        "summary": "Delete Certification",
        "description": "Delete an owned certification.",
        "operationId": "delete_certification_api_v1_candidate_certifications__item_id__delete",
        "parameters": [
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/achievements": {
      "get": {
        "tags": [
          "candidate"
        ],
        "summary": "List Achievements",
        "description": "List candidate achievements.",
        "operationId": "list_achievements_api_v1_candidate_achievements_get",
        "parameters": [
          {
            "name": "is_verified",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Is Verified"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/CandidateAchievementResponse"
                  },
                  "title": "Response List Achievements Api V1 Candidate Achievements Get"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Create Achievement",
        "description": "Create an unverified `USER_ENTERED` achievement.",
        "operationId": "create_achievement_api_v1_candidate_achievements_post",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateAchievementCreateRequest"
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateAchievementResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/achievements/{achievement_id}": {
      "patch": {
        "tags": [
          "candidate"
        ],
        "summary": "Update Achievement",
        "description": "Update an owned achievement (resets verification on content edits).",
        "operationId": "update_achievement_api_v1_candidate_achievements__achievement_id__patch",
        "parameters": [
          {
            "name": "achievement_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Achievement Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CandidateAchievementUpdateRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CandidateAchievementResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "candidate"
        ],
        "summary": "Delete Achievement",
        "description": "Delete an owned achievement.",
        "operationId": "delete_achievement_api_v1_candidate_achievements__achievement_id__delete",
        "parameters": [
          {
            "name": "achievement_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Achievement Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/{section}/{item_id}/verify": {
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Verify Section Item",
        "description": "Explicitly verify (or toggle verification of) an owned candidate section item.",
        "operationId": "verify_section_item_api_v1_candidate__section___item_id__verify_post",
        "parameters": [
          {
            "name": "section",
            "in": "path",
            "required": true,
            "schema": {
              "$ref": "#/components/schemas/CandidateSection"
            }
          },
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "anyOf": [
                  {
                    "$ref": "#/components/schemas/VerifyRequest"
                  },
                  {
                    "type": "null"
                  }
                ],
                "title": "Payload"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/VerificationStatusResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/candidate/{section}/{item_id}/unverify": {
      "post": {
        "tags": [
          "candidate"
        ],
        "summary": "Unverify Section Item",
        "description": "Explicitly unverify an owned candidate section item.",
        "operationId": "unverify_section_item_api_v1_candidate__section___item_id__unverify_post",
        "parameters": [
          {
            "name": "section",
            "in": "path",
            "required": true,
            "schema": {
              "$ref": "#/components/schemas/CandidateSection"
            }
          },
          {
            "name": "item_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Item Id"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/VerificationStatusResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/resumes/upload": {
      "post": {
        "tags": [
          "resumes"
        ],
        "summary": "Upload Resume",
        "description": "Upload a PDF/DOCX resume with strict size, container, and provenance checks.",
        "operationId": "upload_resume_api_v1_resumes_upload_post",
        "requestBody": {
          "content": {
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/Body_upload_resume_api_v1_resumes_upload_post"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ResumeDetailResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/resumes": {
      "get": {
        "tags": [
          "resumes"
        ],
        "summary": "List Resumes",
        "description": "List candidate-owned non-deleted resumes with allowlisted sorting.",
        "operationId": "list_resumes_api_v1_resumes_get",
        "parameters": [
          {
            "name": "include_archived",
            "in": "query",
            "required": false,
            "schema": {
              "type": "boolean",
              "default": false,
              "title": "Include Archived"
            }
          },
          {
            "name": "page",
            "in": "query",
            "required": false,
            "schema": {
              "type": "integer",
              "minimum": 1,
              "description": "1-indexed page number",
              "default": 1,
              "title": "Page"
            },
            "description": "1-indexed page number"
          },
          {
            "name": "page_size",
            "in": "query",
            "required": false,
            "schema": {
              "type": "integer",
              "maximum": 100,
              "minimum": 1,
              "description": "Items per page (1..100)",
              "default": 20,
              "title": "Page Size"
            },
            "description": "Items per page (1..100)"
          },
          {
            "name": "sort_by",
            "in": "query",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "description": "Allowlisted sort column",
              "title": "Sort By"
            },
            "description": "Allowlisted sort column"
          },
          {
            "name": "sort_order",
            "in": "query",
            "required": false,
            "schema": {
              "enum": [
                "asc",
                "desc"
              ],
              "type": "string",
              "description": "Sort direction",
              "default": "desc",
              "title": "Sort Order"
            },
            "description": "Sort direction"
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PaginatedResponse_ResumeSummaryResponse_"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/resumes/{resume_id}": {
      "get": {
        "tags": [
          "resumes"
        ],
        "summary": "Get Resume Detail",
        "description": "Retrieve a single candidate-owned resume with extracted sections and skills.",
        "operationId": "get_resume_detail_api_v1_resumes__resume_id__get",
        "parameters": [
          {
            "name": "resume_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Resume Id"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ResumeDetailResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      },
      "delete": {
        "tags": [
          "resumes"
        ],
        "summary": "Delete Resume",
        "description": "Soft-delete a non-master resume and purge its physical file if unreferenced.",
        "operationId": "delete_resume_api_v1_resumes__resume_id__delete",
        "parameters": [
          {
            "name": "resume_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Resume Id"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/resumes/{resume_id}/set-master": {
      "post": {
        "tags": [
          "resumes"
        ],
        "summary": "Set Master Resume",
        "description": "Explicitly designate a resume as active master, archiving any prior master.",
        "operationId": "set_master_resume_api_v1_resumes__resume_id__set_master_post",
        "parameters": [
          {
            "name": "resume_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Resume Id"
            }
          }
        ],
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/SetMasterResumeRequest"
              }
            }
          }
        },
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ResumeSummaryResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/resumes/{resume_id}/archive": {
      "post": {
        "tags": [
          "resumes"
        ],
        "summary": "Archive Resume",
        "description": "Archive a non-master, non-deleted resume while retaining its physical file.",
        "operationId": "archive_resume_api_v1_resumes__resume_id__archive_post",
        "parameters": [
          {
            "name": "resume_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Resume Id"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ResumeSummaryResponse"
                }
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    },
    "/api/v1/resumes/{resume_id}/download": {
      "get": {
        "tags": [
          "resumes"
        ],
        "summary": "Download Resume",
        "description": "Stream an authenticated private resume download with strict security headers.",
        "operationId": "download_resume_api_v1_resumes__resume_id__download_get",
        "parameters": [
          {
            "name": "resume_id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid",
              "title": "Resume Id"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {}
              }
            }
          },
          "422": {
            "description": "Validation Error",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            }
          }
        }
      }
    }
  },
  "components": {
    "schemas": {
      "AchievementCategory": {
        "type": "string",
        "enum": [
          "AWARD",
          "HACKATHON",
          "COMPETITION",
          "SCHOLARSHIP",
          "PUBLICATION",
          "OPEN_SOURCE",
          "LEADERSHIP",
          "OTHER"
        ],
        "title": "AchievementCategory"
      },
      "AiProviderHealthCheck": {
        "properties": {
          "status": {
            "type": "string",
            "enum": [
              "available",
              "unavailable"
            ],
            "title": "Status"
          },
          "provider": {
            "type": "string",
            "title": "Provider"
          }
        },
        "type": "object",
        "required": [
          "status",
          "provider"
        ],
        "title": "AiProviderHealthCheck"
      },
      "AuthLoginRequest": {
        "properties": {
          "passphrase": {
            "anyOf": [
              {
                "type": "string",
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Passphrase"
          },
          "token": {
            "anyOf": [
              {
                "type": "string",
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Token"
          },
          "issue_cookie": {
            "type": "boolean",
            "title": "Issue Cookie",
            "default": true
          }
        },
        "type": "object",
        "title": "AuthLoginRequest",
        "description": "Login request accepting `passphrase` or `token` per API_DESIGN.md \u00a73.2."
      },
      "AuthLoginResponse": {
        "properties": {
          "authenticated": {
            "type": "boolean",
            "title": "Authenticated"
          },
          "actor": {
            "type": "string",
            "title": "Actor"
          },
          "access_token": {
            "type": "string",
            "title": "Access Token"
          },
          "token_type": {
            "type": "string",
            "const": "bearer",
            "title": "Token Type",
            "default": "bearer"
          },
          "expires_at": {
            "type": "string",
            "format": "date-time",
            "title": "Expires At"
          }
        },
        "type": "object",
        "required": [
          "authenticated",
          "actor",
          "access_token",
          "expires_at"
        ],
        "title": "AuthLoginResponse"
      },
      "AuthLogoutResponse": {
        "properties": {
          "authenticated": {
            "type": "boolean",
            "title": "Authenticated",
            "default": false
          }
        },
        "type": "object",
        "title": "AuthLogoutResponse"
      },
      "AuthSessionResponse": {
        "properties": {
          "authenticated": {
            "type": "boolean",
            "title": "Authenticated"
          },
          "actor": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Actor"
          },
          "auth_mode": {
            "anyOf": [
              {
                "type": "string",
                "enum": [
                  "bearer",
                  "cookie"
                ]
              },
              {
                "type": "null"
              }
            ],
            "title": "Auth Mode"
          },
          "expires_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Expires At"
          }
        },
        "type": "object",
        "required": [
          "authenticated"
        ],
        "title": "AuthSessionResponse"
      },
      "AvailabilityWindowType": {
        "type": "string",
        "enum": [
          "INTERNSHIP_WINDOW",
          "EXAM_BLACKOUT",
          "NOTICE_PERIOD",
          "AVAILABLE_FROM",
          "CONTINUATION_WINDOW"
        ],
        "title": "AvailabilityWindowType"
      },
      "Body_upload_resume_api_v1_resumes_upload_post": {
        "properties": {
          "file": {
            "type": "string",
            "contentMediaType": "application/octet-stream",
            "title": "File"
          },
          "version_label": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Version Label"
          }
        },
        "type": "object",
        "required": [
          "file"
        ],
        "title": "Body_upload_resume_api_v1_resumes_upload_post"
      },
      "CandidateAchievementCreateRequest": {
        "properties": {
          "title": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Title"
          },
          "category": {
            "$ref": "#/components/schemas/AchievementCategory",
            "default": "AWARD"
          },
          "issuer": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Issuer"
          },
          "achieved_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Achieved Date"
          },
          "description": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 2000
              },
              {
                "type": "null"
              }
            ],
            "title": "Description"
          },
          "url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Url"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "title"
        ],
        "title": "CandidateAchievementCreateRequest",
        "description": "Create payload for `candidate_achievements` (ADR-007)."
      },
      "CandidateAchievementResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "title": {
            "type": "string",
            "title": "Title"
          },
          "category": {
            "$ref": "#/components/schemas/AchievementCategory"
          },
          "issuer": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Issuer"
          },
          "achieved_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Achieved Date"
          },
          "description": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Description"
          },
          "url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Url"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "source_resume_id": {
            "anyOf": [
              {
                "type": "string",
                "format": "uuid"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Resume Id"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "title",
          "category",
          "issuer",
          "achieved_date",
          "description",
          "url",
          "origin",
          "is_verified",
          "verified_at",
          "source_resume_id",
          "created_at",
          "updated_at"
        ],
        "title": "CandidateAchievementResponse",
        "description": "Serialized `candidate_achievements` response."
      },
      "CandidateAchievementUpdateRequest": {
        "properties": {
          "title": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          },
          "category": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/AchievementCategory"
              },
              {
                "type": "null"
              }
            ]
          },
          "issuer": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Issuer"
          },
          "achieved_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Achieved Date"
          },
          "description": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 2000
              },
              {
                "type": "null"
              }
            ],
            "title": "Description"
          },
          "url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Url"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidateAchievementUpdateRequest",
        "description": "Partial update payload for `candidate_achievements` (ADR-007)."
      },
      "CandidateAvailabilityCreateRequest": {
        "properties": {
          "window_type": {
            "$ref": "#/components/schemas/AvailabilityWindowType"
          },
          "label": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Label"
          },
          "start_date": {
            "type": "string",
            "format": "date",
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_available": {
            "type": "boolean",
            "title": "Is Available",
            "default": true
          },
          "exam_name": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Exam Name"
          },
          "notes": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 2000
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "window_type",
          "label",
          "start_date"
        ],
        "title": "CandidateAvailabilityCreateRequest",
        "description": "Create payload for `candidate_availability`."
      },
      "CandidateAvailabilityResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "window_type": {
            "$ref": "#/components/schemas/AvailabilityWindowType"
          },
          "label": {
            "type": "string",
            "title": "Label"
          },
          "start_date": {
            "type": "string",
            "format": "date",
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_available": {
            "type": "boolean",
            "title": "Is Available"
          },
          "exam_name": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Exam Name"
          },
          "notes": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "window_type",
          "label",
          "start_date",
          "end_date",
          "is_available",
          "exam_name",
          "notes",
          "origin",
          "is_verified",
          "verified_at",
          "created_at",
          "updated_at"
        ],
        "title": "CandidateAvailabilityResponse",
        "description": "Serialized `candidate_availability` response."
      },
      "CandidateAvailabilityUpdateRequest": {
        "properties": {
          "window_type": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/AvailabilityWindowType"
              },
              {
                "type": "null"
              }
            ]
          },
          "label": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Label"
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_available": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Is Available"
          },
          "exam_name": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Exam Name"
          },
          "notes": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 2000
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidateAvailabilityUpdateRequest",
        "description": "Partial update payload for `candidate_availability`."
      },
      "CandidateCertificationCreateRequest": {
        "properties": {
          "name": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Name"
          },
          "issuer": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Issuer"
          },
          "credential_id": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Credential Id"
          },
          "credential_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Credential Url"
          },
          "issued_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Issued Date"
          },
          "expires_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Expires Date"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "name",
          "issuer"
        ],
        "title": "CandidateCertificationCreateRequest",
        "description": "Create payload for `candidate_certifications`."
      },
      "CandidateCertificationResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "name": {
            "type": "string",
            "title": "Name"
          },
          "issuer": {
            "type": "string",
            "title": "Issuer"
          },
          "credential_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Credential Id"
          },
          "credential_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Credential Url"
          },
          "issued_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Issued Date"
          },
          "expires_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Expires Date"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "source_resume_id": {
            "anyOf": [
              {
                "type": "string",
                "format": "uuid"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Resume Id"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "name",
          "issuer",
          "credential_id",
          "credential_url",
          "issued_date",
          "expires_date",
          "origin",
          "is_verified",
          "verified_at",
          "source_resume_id",
          "created_at",
          "updated_at"
        ],
        "title": "CandidateCertificationResponse",
        "description": "Serialized `candidate_certifications` response."
      },
      "CandidateCertificationUpdateRequest": {
        "properties": {
          "name": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Name"
          },
          "issuer": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Issuer"
          },
          "credential_id": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Credential Id"
          },
          "credential_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Credential Url"
          },
          "issued_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Issued Date"
          },
          "expires_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Expires Date"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidateCertificationUpdateRequest",
        "description": "Partial update payload for `candidate_certifications`."
      },
      "CandidateEducationCreateRequest": {
        "properties": {
          "degree": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Degree"
          },
          "field_of_study": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Field Of Study"
          },
          "institution": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Institution"
          },
          "batch_label": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 50
              },
              {
                "type": "null"
              }
            ],
            "title": "Batch Label"
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "graduation_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Graduation Date"
          },
          "expected_graduation_month": {
            "anyOf": [
              {
                "type": "integer",
                "maximum": 12.0,
                "minimum": 1.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Expected Graduation Month"
          },
          "expected_graduation_year": {
            "anyOf": [
              {
                "type": "integer",
                "maximum": 2100.0,
                "minimum": 1950.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Expected Graduation Year"
          },
          "is_current": {
            "type": "boolean",
            "title": "Is Current",
            "default": true
          },
          "cgpa": {
            "anyOf": [
              {
                "type": "number",
                "maximum": 10.0,
                "minimum": 0.0
              },
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Cgpa"
          },
          "percentage": {
            "anyOf": [
              {
                "type": "number",
                "maximum": 100.0,
                "minimum": 0.0
              },
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Percentage"
          },
          "active_backlogs": {
            "anyOf": [
              {
                "type": "integer",
                "minimum": 0.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Active Backlogs"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "degree",
          "institution"
        ],
        "title": "CandidateEducationCreateRequest",
        "description": "Create payload for `candidate_education`."
      },
      "CandidateEducationResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "degree": {
            "type": "string",
            "title": "Degree"
          },
          "field_of_study": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Field Of Study"
          },
          "institution": {
            "type": "string",
            "title": "Institution"
          },
          "batch_label": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Batch Label"
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "graduation_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Graduation Date"
          },
          "expected_graduation_month": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Expected Graduation Month"
          },
          "expected_graduation_year": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Expected Graduation Year"
          },
          "is_current": {
            "type": "boolean",
            "title": "Is Current"
          },
          "cgpa": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Cgpa"
          },
          "percentage": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Percentage"
          },
          "active_backlogs": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Active Backlogs"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "source_resume_id": {
            "anyOf": [
              {
                "type": "string",
                "format": "uuid"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Resume Id"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "degree",
          "field_of_study",
          "institution",
          "batch_label",
          "start_date",
          "graduation_date",
          "expected_graduation_month",
          "expected_graduation_year",
          "is_current",
          "cgpa",
          "percentage",
          "active_backlogs",
          "origin",
          "is_verified",
          "verified_at",
          "source_resume_id",
          "created_at",
          "updated_at"
        ],
        "title": "CandidateEducationResponse",
        "description": "Serialized `candidate_education` response."
      },
      "CandidateEducationUpdateRequest": {
        "properties": {
          "degree": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Degree"
          },
          "field_of_study": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Field Of Study"
          },
          "institution": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Institution"
          },
          "batch_label": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 50
              },
              {
                "type": "null"
              }
            ],
            "title": "Batch Label"
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "graduation_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Graduation Date"
          },
          "expected_graduation_month": {
            "anyOf": [
              {
                "type": "integer",
                "maximum": 12.0,
                "minimum": 1.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Expected Graduation Month"
          },
          "expected_graduation_year": {
            "anyOf": [
              {
                "type": "integer",
                "maximum": 2100.0,
                "minimum": 1950.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Expected Graduation Year"
          },
          "is_current": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Is Current"
          },
          "cgpa": {
            "anyOf": [
              {
                "type": "number",
                "maximum": 10.0,
                "minimum": 0.0
              },
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Cgpa"
          },
          "percentage": {
            "anyOf": [
              {
                "type": "number",
                "maximum": 100.0,
                "minimum": 0.0
              },
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Percentage"
          },
          "active_backlogs": {
            "anyOf": [
              {
                "type": "integer",
                "minimum": 0.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Active Backlogs"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidateEducationUpdateRequest",
        "description": "Partial update payload for `candidate_education`."
      },
      "CandidateExperienceCreateRequest": {
        "properties": {
          "company_name": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Company Name"
          },
          "role_title": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Role Title"
          },
          "employment_type": {
            "$ref": "#/components/schemas/EmploymentType",
            "default": "INTERNSHIP"
          },
          "location": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Location"
          },
          "workplace_type": {
            "$ref": "#/components/schemas/WorkplaceType",
            "default": "UNSPECIFIED"
          },
          "start_date": {
            "type": "string",
            "format": "date",
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_current": {
            "type": "boolean",
            "title": "Is Current",
            "default": false
          },
          "description": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 5000
              },
              {
                "type": "null"
              }
            ],
            "title": "Description"
          },
          "highlights": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Highlights"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "company_name",
          "role_title",
          "start_date"
        ],
        "title": "CandidateExperienceCreateRequest",
        "description": "Create payload for `candidate_experience`."
      },
      "CandidateExperienceResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "company_name": {
            "type": "string",
            "title": "Company Name"
          },
          "role_title": {
            "type": "string",
            "title": "Role Title"
          },
          "employment_type": {
            "$ref": "#/components/schemas/EmploymentType"
          },
          "location": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Location"
          },
          "workplace_type": {
            "$ref": "#/components/schemas/WorkplaceType"
          },
          "start_date": {
            "type": "string",
            "format": "date",
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_current": {
            "type": "boolean",
            "title": "Is Current"
          },
          "description": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Description"
          },
          "highlights": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Highlights"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "source_resume_id": {
            "anyOf": [
              {
                "type": "string",
                "format": "uuid"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Resume Id"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "company_name",
          "role_title",
          "employment_type",
          "location",
          "workplace_type",
          "start_date",
          "end_date",
          "is_current",
          "description",
          "highlights",
          "origin",
          "is_verified",
          "verified_at",
          "source_resume_id",
          "created_at",
          "updated_at"
        ],
        "title": "CandidateExperienceResponse",
        "description": "Serialized `candidate_experience` response."
      },
      "CandidateExperienceUpdateRequest": {
        "properties": {
          "company_name": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Company Name"
          },
          "role_title": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Role Title"
          },
          "employment_type": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/EmploymentType"
              },
              {
                "type": "null"
              }
            ]
          },
          "location": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200
              },
              {
                "type": "null"
              }
            ],
            "title": "Location"
          },
          "workplace_type": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/WorkplaceType"
              },
              {
                "type": "null"
              }
            ]
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_current": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Is Current"
          },
          "description": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 5000
              },
              {
                "type": "null"
              }
            ],
            "title": "Description"
          },
          "highlights": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Highlights"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidateExperienceUpdateRequest",
        "description": "Partial update payload for `candidate_experience`."
      },
      "CandidateOrigin": {
        "type": "string",
        "enum": [
          "SYSTEM_SEEDED",
          "USER_ENTERED",
          "RESUME_EXTRACTED",
          "AI_SUGGESTED"
        ],
        "title": "CandidateOrigin",
        "description": "Provenance categories distinguishing seeded, user-entered, and extracted data."
      },
      "CandidatePreferencesResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "target_roles": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Target Roles"
          },
          "preferred_locations": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Preferred Locations"
          },
          "workplace_types": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Workplace Types"
          },
          "preferred_employment_types": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Preferred Employment Types"
          },
          "ppo_priority": {
            "$ref": "#/components/schemas/PpoPriority"
          },
          "min_stipend_inr": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Min Stipend Inr"
          },
          "min_salary_inr": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Min Salary Inr"
          },
          "preferred_start_from": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Preferred Start From"
          },
          "preferred_start_to": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Preferred Start To"
          },
          "willing_to_continue_beyond_april": {
            "type": "boolean",
            "title": "Willing To Continue Beyond April"
          },
          "willing_to_relocate": {
            "type": "boolean",
            "title": "Willing To Relocate"
          },
          "notes": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "target_roles",
          "preferred_locations",
          "workplace_types",
          "preferred_employment_types",
          "ppo_priority",
          "min_stipend_inr",
          "min_salary_inr",
          "preferred_start_from",
          "preferred_start_to",
          "willing_to_continue_beyond_april",
          "willing_to_relocate",
          "notes",
          "origin",
          "is_verified",
          "verified_at",
          "created_at",
          "updated_at"
        ],
        "title": "CandidatePreferencesResponse",
        "description": "Serialized 1:1 `candidate_preferences` response."
      },
      "CandidatePreferencesUpsertRequest": {
        "properties": {
          "target_roles": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Target Roles"
          },
          "preferred_locations": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Preferred Locations"
          },
          "workplace_types": {
            "items": {
              "$ref": "#/components/schemas/WorkplaceType"
            },
            "type": "array",
            "title": "Workplace Types"
          },
          "preferred_employment_types": {
            "items": {
              "type": "string",
              "enum": [
                "INTERNSHIP",
                "FRESHER",
                "FULL_TIME",
                "CONTRACT",
                "OTHER"
              ]
            },
            "type": "array",
            "title": "Preferred Employment Types"
          },
          "ppo_priority": {
            "$ref": "#/components/schemas/PpoPriority",
            "default": "HIGH"
          },
          "min_stipend_inr": {
            "anyOf": [
              {
                "type": "integer",
                "minimum": 0.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Min Stipend Inr"
          },
          "min_salary_inr": {
            "anyOf": [
              {
                "type": "integer",
                "minimum": 0.0
              },
              {
                "type": "null"
              }
            ],
            "title": "Min Salary Inr"
          },
          "preferred_start_from": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Preferred Start From"
          },
          "preferred_start_to": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Preferred Start To"
          },
          "willing_to_continue_beyond_april": {
            "type": "boolean",
            "title": "Willing To Continue Beyond April",
            "default": true
          },
          "willing_to_relocate": {
            "type": "boolean",
            "title": "Willing To Relocate",
            "default": true
          },
          "notes": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 2000
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidatePreferencesUpsertRequest",
        "description": "Create/update payload for 1:1 `candidate_preferences`."
      },
      "CandidateProfileResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "full_name": {
            "type": "string",
            "title": "Full Name"
          },
          "email": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Email"
          },
          "phone": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Phone"
          },
          "current_city": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Current City"
          },
          "current_state": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Current State"
          },
          "country": {
            "type": "string",
            "title": "Country"
          },
          "headline": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Headline"
          },
          "summary": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Summary"
          },
          "github_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Github Url"
          },
          "portfolio_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Portfolio Url"
          },
          "linkedin_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Linkedin Url"
          },
          "is_active": {
            "type": "boolean",
            "title": "Is Active"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          },
          "preferences": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/CandidatePreferencesResponse"
              },
              {
                "type": "null"
              }
            ]
          },
          "section_counts": {
            "$ref": "#/components/schemas/CandidateSectionCounts"
          },
          "completeness_score": {
            "type": "number",
            "maximum": 100.0,
            "minimum": 0.0,
            "title": "Completeness Score"
          }
        },
        "type": "object",
        "required": [
          "id",
          "full_name",
          "email",
          "phone",
          "current_city",
          "current_state",
          "country",
          "headline",
          "summary",
          "github_url",
          "portfolio_url",
          "linkedin_url",
          "is_active",
          "origin",
          "is_verified",
          "verified_at",
          "created_at",
          "updated_at",
          "section_counts",
          "completeness_score"
        ],
        "title": "CandidateProfileResponse",
        "description": "Master candidate profile response including preferences, counts, and completeness."
      },
      "CandidateProfileUpsertRequest": {
        "properties": {
          "full_name": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Full Name"
          },
          "email": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 320
              },
              {
                "type": "null"
              }
            ],
            "title": "Email"
          },
          "phone": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 50
              },
              {
                "type": "null"
              }
            ],
            "title": "Phone"
          },
          "current_city": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 120
              },
              {
                "type": "null"
              }
            ],
            "title": "Current City"
          },
          "current_state": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 120
              },
              {
                "type": "null"
              }
            ],
            "title": "Current State"
          },
          "country": {
            "type": "string",
            "maxLength": 120,
            "minLength": 1,
            "title": "Country",
            "default": "India"
          },
          "headline": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 300
              },
              {
                "type": "null"
              }
            ],
            "title": "Headline"
          },
          "summary": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 5000
              },
              {
                "type": "null"
              }
            ],
            "title": "Summary"
          },
          "github_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Github Url"
          },
          "portfolio_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Portfolio Url"
          },
          "linkedin_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Linkedin Url"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "full_name"
        ],
        "title": "CandidateProfileUpsertRequest",
        "description": "Create/update payload for active `candidate_profiles`."
      },
      "CandidateProjectCreateRequest": {
        "properties": {
          "title": {
            "type": "string",
            "maxLength": 200,
            "minLength": 1,
            "title": "Title"
          },
          "role": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 150
              },
              {
                "type": "null"
              }
            ],
            "title": "Role"
          },
          "tech_stack": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Tech Stack"
          },
          "description": {
            "type": "string",
            "maxLength": 5000,
            "minLength": 1,
            "title": "Description"
          },
          "highlights": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Highlights"
          },
          "repo_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Repo Url"
          },
          "live_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Live Url"
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_current": {
            "type": "boolean",
            "title": "Is Current",
            "default": false
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "title",
          "description"
        ],
        "title": "CandidateProjectCreateRequest",
        "description": "Create payload for `candidate_projects`."
      },
      "CandidateProjectResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "title": {
            "type": "string",
            "title": "Title"
          },
          "role": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Role"
          },
          "tech_stack": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Tech Stack"
          },
          "description": {
            "type": "string",
            "title": "Description"
          },
          "highlights": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Highlights"
          },
          "repo_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Repo Url"
          },
          "live_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Live Url"
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_current": {
            "type": "boolean",
            "title": "Is Current"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "source_resume_id": {
            "anyOf": [
              {
                "type": "string",
                "format": "uuid"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Resume Id"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "title",
          "role",
          "tech_stack",
          "description",
          "highlights",
          "repo_url",
          "live_url",
          "start_date",
          "end_date",
          "is_current",
          "origin",
          "is_verified",
          "verified_at",
          "source_resume_id",
          "created_at",
          "updated_at"
        ],
        "title": "CandidateProjectResponse",
        "description": "Serialized `candidate_projects` response."
      },
      "CandidateProjectUpdateRequest": {
        "properties": {
          "title": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 200,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          },
          "role": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 150
              },
              {
                "type": "null"
              }
            ],
            "title": "Role"
          },
          "tech_stack": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Tech Stack"
          },
          "description": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 5000,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Description"
          },
          "highlights": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Highlights"
          },
          "repo_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Repo Url"
          },
          "live_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Live Url"
          },
          "start_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "Start Date"
          },
          "end_date": {
            "anyOf": [
              {
                "type": "string",
                "format": "date"
              },
              {
                "type": "null"
              }
            ],
            "title": "End Date"
          },
          "is_current": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Is Current"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidateProjectUpdateRequest",
        "description": "Partial update payload for `candidate_projects`."
      },
      "CandidateSection": {
        "type": "string",
        "enum": [
          "availability",
          "skills",
          "projects",
          "education",
          "experience",
          "certifications",
          "achievements"
        ],
        "title": "CandidateSection",
        "description": "Child qualification/availability sections supporting CRUD and item verification."
      },
      "CandidateSectionCounts": {
        "properties": {
          "availability": {
            "$ref": "#/components/schemas/SectionVerificationCounts"
          },
          "skills": {
            "$ref": "#/components/schemas/SectionVerificationCounts"
          },
          "projects": {
            "$ref": "#/components/schemas/SectionVerificationCounts"
          },
          "education": {
            "$ref": "#/components/schemas/SectionVerificationCounts"
          },
          "experience": {
            "$ref": "#/components/schemas/SectionVerificationCounts"
          },
          "certifications": {
            "$ref": "#/components/schemas/SectionVerificationCounts"
          },
          "achievements": {
            "$ref": "#/components/schemas/SectionVerificationCounts"
          }
        },
        "type": "object",
        "required": [
          "availability",
          "skills",
          "projects",
          "education",
          "experience",
          "certifications",
          "achievements"
        ],
        "title": "CandidateSectionCounts",
        "description": "Per-section verification breakdown across all 7 child candidate sections."
      },
      "CandidateSkillCreateRequest": {
        "properties": {
          "skill_name": {
            "type": "string",
            "maxLength": 120,
            "minLength": 1,
            "title": "Skill Name"
          },
          "category": {
            "$ref": "#/components/schemas/SkillCategory",
            "default": "TECHNICAL"
          },
          "proficiency": {
            "$ref": "#/components/schemas/SkillProficiency",
            "default": "INTERMEDIATE"
          },
          "years_experience": {
            "anyOf": [
              {
                "type": "number",
                "maximum": 99.0,
                "minimum": 0.0
              },
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Years Experience"
          },
          "is_primary": {
            "type": "boolean",
            "title": "Is Primary",
            "default": false
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "skill_name"
        ],
        "title": "CandidateSkillCreateRequest",
        "description": "Create payload for `candidate_skills`."
      },
      "CandidateSkillResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "skill_name": {
            "type": "string",
            "title": "Skill Name"
          },
          "normalized_name": {
            "type": "string",
            "title": "Normalized Name"
          },
          "category": {
            "$ref": "#/components/schemas/SkillCategory"
          },
          "proficiency": {
            "$ref": "#/components/schemas/SkillProficiency"
          },
          "years_experience": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Years Experience"
          },
          "is_primary": {
            "type": "boolean",
            "title": "Is Primary"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          },
          "source_resume_id": {
            "anyOf": [
              {
                "type": "string",
                "format": "uuid"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Resume Id"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "skill_name",
          "normalized_name",
          "category",
          "proficiency",
          "years_experience",
          "is_primary",
          "origin",
          "is_verified",
          "verified_at",
          "source_resume_id",
          "created_at",
          "updated_at"
        ],
        "title": "CandidateSkillResponse",
        "description": "Serialized `candidate_skills` response."
      },
      "CandidateSkillUpdateRequest": {
        "properties": {
          "skill_name": {
            "anyOf": [
              {
                "type": "string",
                "maxLength": 120,
                "minLength": 1
              },
              {
                "type": "null"
              }
            ],
            "title": "Skill Name"
          },
          "category": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/SkillCategory"
              },
              {
                "type": "null"
              }
            ]
          },
          "proficiency": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/SkillProficiency"
              },
              {
                "type": "null"
              }
            ]
          },
          "years_experience": {
            "anyOf": [
              {
                "type": "number",
                "maximum": 99.0,
                "minimum": 0.0
              },
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Years Experience"
          },
          "is_primary": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Is Primary"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "CandidateSkillUpdateRequest",
        "description": "Partial update payload for `candidate_skills`."
      },
      "DatabaseHealthCheck": {
        "properties": {
          "status": {
            "type": "string",
            "enum": [
              "ok",
              "error"
            ],
            "title": "Status"
          },
          "latency_ms": {
            "type": "number",
            "title": "Latency Ms"
          },
          "detail": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Detail"
          }
        },
        "type": "object",
        "required": [
          "status",
          "latency_ms"
        ],
        "title": "DatabaseHealthCheck"
      },
      "EmploymentType": {
        "type": "string",
        "enum": [
          "INTERNSHIP",
          "FULL_TIME",
          "PART_TIME",
          "CONTRACT",
          "FREELANCE",
          "OPEN_SOURCE"
        ],
        "title": "EmploymentType"
      },
      "HTTPValidationError": {
        "properties": {
          "detail": {
            "items": {
              "$ref": "#/components/schemas/ValidationError"
            },
            "type": "array",
            "title": "Detail"
          }
        },
        "type": "object",
        "title": "HTTPValidationError"
      },
      "HealthResponse": {
        "properties": {
          "status": {
            "type": "string",
            "const": "ok",
            "title": "Status",
            "default": "ok"
          },
          "service": {
            "type": "string",
            "title": "Service"
          },
          "version": {
            "type": "string",
            "title": "Version"
          },
          "environment": {
            "type": "string",
            "title": "Environment"
          },
          "timestamp": {
            "type": "string",
            "format": "date-time",
            "title": "Timestamp"
          }
        },
        "type": "object",
        "required": [
          "service",
          "version",
          "environment",
          "timestamp"
        ],
        "title": "HealthResponse",
        "description": "Liveness response for `GET /api/v1/health`."
      },
      "PaginatedResponse_ResumeSummaryResponse_": {
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/ResumeSummaryResponse"
            },
            "type": "array",
            "title": "Items"
          },
          "total": {
            "type": "integer",
            "minimum": 0.0,
            "title": "Total"
          },
          "page": {
            "type": "integer",
            "minimum": 1.0,
            "title": "Page"
          },
          "page_size": {
            "type": "integer",
            "maximum": 100.0,
            "minimum": 1.0,
            "title": "Page Size"
          },
          "total_pages": {
            "type": "integer",
            "minimum": 0.0,
            "title": "Total Pages"
          }
        },
        "type": "object",
        "required": [
          "items",
          "total",
          "page",
          "page_size",
          "total_pages"
        ],
        "title": "PaginatedResponse[ResumeSummaryResponse]"
      },
      "PpoPriority": {
        "type": "string",
        "enum": [
          "REQUIRED",
          "HIGH",
          "MEDIUM",
          "LOW"
        ],
        "title": "PpoPriority"
      },
      "ReadinessChecks": {
        "properties": {
          "database": {
            "$ref": "#/components/schemas/DatabaseHealthCheck"
          },
          "scheduler": {
            "$ref": "#/components/schemas/SchedulerHealthCheck"
          },
          "ai_provider": {
            "$ref": "#/components/schemas/AiProviderHealthCheck"
          }
        },
        "type": "object",
        "required": [
          "database",
          "scheduler",
          "ai_provider"
        ],
        "title": "ReadinessChecks"
      },
      "ReadinessResponse": {
        "properties": {
          "status": {
            "type": "string",
            "enum": [
              "ready",
              "degraded"
            ],
            "title": "Status"
          },
          "checks": {
            "$ref": "#/components/schemas/ReadinessChecks"
          },
          "timestamp": {
            "type": "string",
            "format": "date-time",
            "title": "Timestamp"
          }
        },
        "type": "object",
        "required": [
          "status",
          "checks",
          "timestamp"
        ],
        "title": "ReadinessResponse",
        "description": "Readiness response for `GET /api/v1/health/ready`."
      },
      "ResumeDetailResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "version_label": {
            "type": "string",
            "title": "Version Label"
          },
          "original_filename": {
            "type": "string",
            "title": "Original Filename"
          },
          "file_hash": {
            "type": "string",
            "title": "File Hash"
          },
          "file_size_bytes": {
            "type": "integer",
            "title": "File Size Bytes"
          },
          "mime_type": {
            "type": "string",
            "title": "Mime Type"
          },
          "is_master": {
            "type": "boolean",
            "title": "Is Master"
          },
          "parse_status": {
            "$ref": "#/components/schemas/ResumeParseStatus"
          },
          "parse_error": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Parse Error"
          },
          "parsed_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Parsed At"
          },
          "archived_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Archived At"
          },
          "file_purged_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "File Purged At"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          },
          "parsed_text": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Parsed Text"
          },
          "parsed_payload": {
            "anyOf": [
              {
                "additionalProperties": true,
                "type": "object"
              },
              {
                "type": "null"
              }
            ],
            "title": "Parsed Payload"
          },
          "sections": {
            "items": {
              "$ref": "#/components/schemas/ResumeSectionResponse"
            },
            "type": "array",
            "title": "Sections"
          },
          "skills": {
            "items": {
              "$ref": "#/components/schemas/ResumeSkillResponse"
            },
            "type": "array",
            "title": "Skills"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "version_label",
          "original_filename",
          "file_hash",
          "file_size_bytes",
          "mime_type",
          "is_master",
          "parse_status",
          "created_at",
          "updated_at"
        ],
        "title": "ResumeDetailResponse",
        "description": "Detailed resume view including baseline text, provenance metadata, sections, and skills."
      },
      "ResumeParseStatus": {
        "type": "string",
        "enum": [
          "PENDING",
          "PARSING",
          "PARSED",
          "FAILED"
        ],
        "title": "ResumeParseStatus"
      },
      "ResumeSectionResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "section_type": {
            "$ref": "#/components/schemas/ResumeSectionType"
          },
          "heading": {
            "type": "string",
            "title": "Heading"
          },
          "display_order": {
            "type": "integer",
            "title": "Display Order"
          },
          "raw_content": {
            "type": "string",
            "title": "Raw Content"
          },
          "structured_content": {
            "anyOf": [
              {
                "additionalProperties": true,
                "type": "object"
              },
              {
                "items": {},
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Structured Content"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "section_type",
          "heading",
          "display_order",
          "raw_content",
          "created_at",
          "updated_at"
        ],
        "title": "ResumeSectionResponse",
        "description": "Extracted structural resume section (`resume_sections`)."
      },
      "ResumeSectionType": {
        "type": "string",
        "enum": [
          "SUMMARY",
          "EDUCATION",
          "EXPERIENCE",
          "PROJECTS",
          "SKILLS",
          "CERTIFICATIONS",
          "ACHIEVEMENTS",
          "OTHER"
        ],
        "title": "ResumeSectionType"
      },
      "ResumeSkillResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "skill_name": {
            "type": "string",
            "title": "Skill Name"
          },
          "normalized_name": {
            "type": "string",
            "title": "Normalized Name"
          },
          "section_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Section Type"
          },
          "confidence": {
            "type": "string",
            "title": "Confidence"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "skill_name",
          "normalized_name",
          "confidence",
          "created_at"
        ],
        "title": "ResumeSkillResponse",
        "description": "Extracted resume skill token (`resume_skills`)."
      },
      "ResumeSummaryResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "candidate_id": {
            "type": "string",
            "format": "uuid",
            "title": "Candidate Id"
          },
          "version_label": {
            "type": "string",
            "title": "Version Label"
          },
          "original_filename": {
            "type": "string",
            "title": "Original Filename"
          },
          "file_hash": {
            "type": "string",
            "title": "File Hash"
          },
          "file_size_bytes": {
            "type": "integer",
            "title": "File Size Bytes"
          },
          "mime_type": {
            "type": "string",
            "title": "Mime Type"
          },
          "is_master": {
            "type": "boolean",
            "title": "Is Master"
          },
          "parse_status": {
            "$ref": "#/components/schemas/ResumeParseStatus"
          },
          "parse_error": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Parse Error"
          },
          "parsed_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Parsed At"
          },
          "archived_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Archived At"
          },
          "file_purged_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "File Purged At"
          },
          "created_at": {
            "type": "string",
            "format": "date-time",
            "title": "Created At"
          },
          "updated_at": {
            "type": "string",
            "format": "date-time",
            "title": "Updated At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "candidate_id",
          "version_label",
          "original_filename",
          "file_hash",
          "file_size_bytes",
          "mime_type",
          "is_master",
          "parse_status",
          "created_at",
          "updated_at"
        ],
        "title": "ResumeSummaryResponse",
        "description": "Sanitized resume metadata summary (never exposes internal `file_path`)."
      },
      "SchedulerHealthCheck": {
        "properties": {
          "status": {
            "type": "string",
            "enum": [
              "ok",
              "disabled"
            ],
            "title": "Status"
          },
          "mode": {
            "type": "string",
            "title": "Mode"
          }
        },
        "type": "object",
        "required": [
          "status",
          "mode"
        ],
        "title": "SchedulerHealthCheck"
      },
      "SectionVerificationCounts": {
        "properties": {
          "total": {
            "type": "integer",
            "minimum": 0.0,
            "title": "Total"
          },
          "verified": {
            "type": "integer",
            "minimum": 0.0,
            "title": "Verified"
          },
          "pending_verification": {
            "type": "integer",
            "minimum": 0.0,
            "title": "Pending Verification"
          }
        },
        "type": "object",
        "required": [
          "total",
          "verified",
          "pending_verification"
        ],
        "title": "SectionVerificationCounts",
        "description": "Counts of total, verified, and pending verification items for one section."
      },
      "SetMasterResumeRequest": {
        "properties": {
          "confirm_master_designation": {
            "type": "boolean",
            "title": "Confirm Master Designation"
          }
        },
        "additionalProperties": false,
        "type": "object",
        "required": [
          "confirm_master_designation"
        ],
        "title": "SetMasterResumeRequest",
        "description": "Explicit confirmation payload required by `POST /api/v1/resumes/{id}/set-master`."
      },
      "SkillCategory": {
        "type": "string",
        "enum": [
          "LANGUAGE",
          "FRAMEWORK",
          "DATABASE",
          "CLOUD_DEVOPS",
          "AI_ML",
          "TOOL",
          "TECHNICAL",
          "SOFT_SKILL"
        ],
        "title": "SkillCategory"
      },
      "SkillProficiency": {
        "type": "string",
        "enum": [
          "BEGINNER",
          "INTERMEDIATE",
          "ADVANCED",
          "EXPERT"
        ],
        "title": "SkillProficiency"
      },
      "SystemSettingsBundleResponse": {
        "properties": {
          "scoring_weights": {
            "additionalProperties": {
              "type": "number"
            },
            "type": "object",
            "title": "Scoring Weights"
          },
          "target_locations": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Target Locations"
          },
          "target_categories": {
            "items": {
              "type": "string"
            },
            "type": "array",
            "title": "Target Categories"
          },
          "scheduler_config": {
            "additionalProperties": true,
            "type": "object",
            "title": "Scheduler Config"
          },
          "ai_provider_config": {
            "additionalProperties": true,
            "type": "object",
            "title": "Ai Provider Config"
          }
        },
        "type": "object",
        "required": [
          "scoring_weights",
          "target_locations",
          "target_categories",
          "scheduler_config",
          "ai_provider_config"
        ],
        "title": "SystemSettingsBundleResponse",
        "description": "Default/persisted system settings bundle (`API_DESIGN.md` \u00a74.11)."
      },
      "ValidationError": {
        "properties": {
          "loc": {
            "items": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "integer"
                }
              ]
            },
            "type": "array",
            "title": "Location"
          },
          "msg": {
            "type": "string",
            "title": "Message"
          },
          "type": {
            "type": "string",
            "title": "Error Type"
          },
          "input": {
            "title": "Input"
          },
          "ctx": {
            "type": "object",
            "title": "Context"
          }
        },
        "type": "object",
        "required": [
          "loc",
          "msg",
          "type"
        ],
        "title": "ValidationError"
      },
      "VerificationStatusResponse": {
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "title": "Id"
          },
          "origin": {
            "$ref": "#/components/schemas/CandidateOrigin"
          },
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified"
          },
          "verified_at": {
            "anyOf": [
              {
                "type": "string",
                "format": "date-time"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          }
        },
        "type": "object",
        "required": [
          "id",
          "origin",
          "is_verified",
          "verified_at"
        ],
        "title": "VerificationStatusResponse",
        "description": "Canonical verification transition response (`API_DESIGN.md` \u00a74.1)."
      },
      "VerifyRequest": {
        "properties": {
          "is_verified": {
            "type": "boolean",
            "title": "Is Verified",
            "default": true
          }
        },
        "additionalProperties": false,
        "type": "object",
        "title": "VerifyRequest",
        "description": "Optional verification toggle payload for `/verify` endpoints."
      },
      "WorkplaceType": {
        "type": "string",
        "enum": [
          "REMOTE",
          "HYBRID",
          "ONSITE",
          "UNSPECIFIED"
        ],
        "title": "WorkplaceType"
      }
    }
  }
}
```
