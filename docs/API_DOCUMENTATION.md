# CAREERPILOT AI — OPENAPI DOCUMENTATION (AUTO-EXPORTED)

Generated directly from FastAPI `app.openapi()` (`P0-07`).

## Registered Endpoints
- `/api/v1/auth/login`
- `/api/v1/auth/logout`
- `/api/v1/auth/session`
- `/api/v1/health`
- `/api/v1/health/ready`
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
    }
  },
  "components": {
    "schemas": {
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
      }
    }
  }
}
```
