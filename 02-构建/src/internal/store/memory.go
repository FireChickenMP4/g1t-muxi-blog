package store

import "sync"

// Todo 是一条待办。
type Todo struct {
	ID       int    `json:"id"`
	Title    string `json:"title"`
	Finished bool   `json:"finished"`
}

// Memory 是进程内的待办存储。
type Memory struct {
	mu    sync.RWMutex
	seq   int
	todos map[int]Todo
}

func NewMemory() *Memory {
	return &Memory{todos: make(map[int]Todo)}
}

func (m *Memory) Create(title string) Todo {
	m.mu.Lock()
	defer m.mu.Unlock()

	m.seq++
	t := Todo{ID: m.seq, Title: title}
	m.todos[t.ID] = t
	return t
}

func (m *Memory) List() []Todo {
	m.mu.RLock()
	defer m.mu.RUnlock()

	out := make([]Todo, 0, len(m.todos))
	for _, t := range m.todos {
		out = append(out, t)
	}
	return out
}

func (m *Memory) Update(id int, finished bool) (Todo, bool) {
	m.mu.Lock()
	defer m.mu.Unlock()

	t, ok := m.todos[id]
	if !ok {
		return Todo{}, false
	}
	t.Finished = finished
	m.todos[id] = t
	return t, true
}
