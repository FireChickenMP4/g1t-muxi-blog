package api

import (
	"encoding/json"
	"net/http"

	"example.com/blog-backend/internal/store"
)

// Handler 持有待办接口需要的依赖。
type Handler struct {
	store *store.Memory
}

func New(s *store.Memory) *Handler {
	return &Handler{store: s}
}

// NewMux 注册全部路由，main 和测试共用。
func NewMux(h *Handler) *http.ServeMux {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", h.Health)
	mux.HandleFunc("GET /api/todos", h.ListTodos)
	mux.HandleFunc("POST /api/todos", h.CreateTodo)
	return mux
}

type response struct {
	Code int    `json:"code"`
	Msg  string `json:"msg"`
	Data any    `json:"data"`
}

func writeJSON(w http.ResponseWriter, status int, body response) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(body)
}

func (h *Handler) Health(w http.ResponseWriter, r *http.Request) {
	writeJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: "pong"})
}

func (h *Handler) ListTodos(w http.ResponseWriter, r *http.Request) {
	writeJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: h.store.List()})
}

func (h *Handler) CreateTodo(w http.ResponseWriter, r *http.Request) {
	var req struct {
		Title string `json:"title"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeJSON(w, http.StatusBadRequest, response{Code: 400, Msg: "invalid body"})
		return
	}

	todo := h.store.Create(req.Title)
	writeJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: todo})
}
