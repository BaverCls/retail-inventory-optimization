from app.main import app


def test_read_paths_document_their_supported_errors():
    paths = app.openapi()["paths"]
    expected = {
        "/health": {"200"},
        "/api/v1/overview": {"200", "503"},
        "/api/v1/overview/weekly-sales": {"200", "503"},
        "/api/v1/overview/machine": {"200", "503"},
        "/api/v1/overview/products": {"200", "503"},
        "/api/v1/products": {"200", "422", "503"},
        "/api/v1/products/{product_id}": {"200", "404", "422", "503"},
        "/api/v1/products/{product_id}/weekly-sales": {"200", "404", "422", "503"},
        "/api/v1/forecasts": {"200", "503"},
        "/api/v1/forecasts/{product_id}": {"200", "404", "422", "503"},
        "/api/v1/forecasts/{product_id}/evaluation": {"200", "404", "422", "503"},
        "/api/v1/forecasts/{product_id}/future": {"200", "404", "422", "503"},
        "/api/v1/forecasting/report-4/runs": {"200", "422", "503"},
        "/api/v1/forecasting/report-4/runs/{run_id}": {"200", "404", "422", "503"},
        "/api/v1/forecasting/report-4/runs/{run_id}/evaluation": {"200", "404", "422", "503"},
        "/api/v1/forecasting/report-4/runs/{run_id}/handoff": {"200", "404", "422", "503"},
        "/api/v1/forecasting/report-4/runs/{run_id}/products/{product_id}/planning": {"200", "404", "422", "503"},
        "/api/v1/optimization/runs": {"200", "422", "503"},
        "/api/v1/optimization/runs/{run_id}": {"200", "404", "422", "503"},
        "/api/v1/scenarios": {"200", "503"},
        "/api/v1/scenarios/{scenario_id}": {"200", "404", "422", "503"},
    }
    for path, codes in expected.items():
        responses = paths[path]["get"]["responses"]
        assert set(responses) == codes
        for code in {"404", "503"} & codes:
            schema = responses[code]["content"]["application/json"]["schema"]
            assert schema == {"$ref": "#/components/schemas/ErrorDetail"}
