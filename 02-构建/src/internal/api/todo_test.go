package api_test

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"example.com/blog-backend/internal/api"
	"example.com/blog-backend/internal/store"
)

func newServer(t *testing.T) *httptest.Server {
	t.Helper()
	srv := httptest.NewServer(api.NewMux(api.New(store.NewMemory())))
	t.Cleanup(srv.Close)
	return srv
}

func TestCreateAndList(t *testing.T) {
	srv := newServer(t)

	resp, err := http.Post(srv.URL+"/api/todos", "application/json", bytes.NewBufferString(`{"title":"写复盘"}`))
	if err != nil {
		t.Fatalf("create: %v", err)
	}
	defer resp.Body.Close()

	var created map[string]any
	if err := json.NewDecoder(resp.Body).Decode(&created); err != nil {
		t.Fatalf("decode create: %v", err)
	}

	item, ok := created["data"].(map[string]any)
	if !ok {
		t.Fatalf("data = %v, want object", created["data"])
	}
	if got := item["title"]; got != "写复盘" {
		t.Fatalf("title = %v, want 写复盘", got)
	}

	listResp, err := http.Get(srv.URL + "/api/todos")
	if err != nil {
		t.Fatalf("list: %v", err)
	}
	defer listResp.Body.Close()

	var listed map[string]any
	if err := json.NewDecoder(listResp.Body).Decode(&listed); err != nil {
		t.Fatalf("decode list: %v", err)
	}

	items, ok := listed["data"].([]any)
	if !ok || len(items) != 1 {
		t.Fatalf("data = %v, want one item", listed["data"])
	}
}
