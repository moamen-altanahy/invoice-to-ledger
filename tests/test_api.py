def test_health_and_status(client):
    assert client.get("/api/health").json()["status"] == "ok"
    body = client.get("/api/status").json()
    assert body["service"] == "fatoura"
    assert any(c["name"] == "ledger balances" and c["ok"] for c in body["checks"])


def test_index_and_case_study_are_served(client):
    assert client.get("/").status_code == 200
    assert "Fatoura" in client.get("/case-study").text


def test_samples_list_marks_what_already_ran(client):
    client.get("/api/status")
    body = client.get("/api/samples").json()
    assert len(body["invoices"]) == 8
    assert all(inv["already_ran"] for inv in body["invoices"])


def test_running_a_sample_returns_checks_and_journal(client):
    body = client.post("/api/ingest/sample/03-delta-packaging-clean").json()
    assert body["status"] == "posted"
    assert body["detail_view"]["journal"][0]["lines"]


def test_sheet_csv_is_downloadable(client):
    client.get("/api/status")
    response = client.get("/api/sheet?format=csv")
    assert response.status_code == 200
    assert response.text.splitlines()[0].startswith("row,date,vendor")
    assert "Nile Office Supplies" in response.text


def test_ledger_balances_over_http(client):
    client.get("/api/status")
    body = client.get("/api/ledger").json()
    assert body["balanced"] is True
    assert body["total_debit_cents"] == body["total_credit_cents"] > 0


def test_exception_can_be_resolved(client):
    client.get("/api/status")
    exc = client.get("/api/exceptions").json()["exceptions"][0]
    assert exc["resolved"] == 0
    assert client.post("/api/exceptions/%s/resolve" % exc["id"]).json()["resolved"] == exc["id"]
    again = [e for e in client.get("/api/exceptions").json()["exceptions"] if e["id"] == exc["id"]][0]
    assert again["resolved"] == 1


def test_unknown_invoice_is_a_404(client):
    assert client.get("/api/invoices/nope").status_code == 404


def test_pasted_text_is_ingested(client):
    text = ("Vendor: Delta Packaging\nInvoice No: DP-9999\nInvoice Date: 2026-12-28\n"
            "Subtotal: 500.00\nVAT 14%: 70.00\nTotal: 570.00")
    body = client.post("/api/ingest/text", json={"text": text}).json()
    assert body["status"] == "posted"
    assert body["detail_view"]["invoice"]["total_cents"] == 57000


def test_upload_of_a_pdf_works(client):
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, "data", "invoices", "03-delta-packaging-clean.pdf")
    with open(path, "rb") as fh:
        files = {"file": ("invoice.pdf", fh.read(), "application/pdf")}
    body = client.post("/api/ingest/upload", files=files).json()
    assert body["status"] == "posted"
    assert body["detail_view"]["invoice"]["invoice_no"] == "DP-881"
