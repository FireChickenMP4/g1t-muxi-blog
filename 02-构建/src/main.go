package main

import (
	"log"
	"net/http"

	"example.com/blog-backend/internal/api"
	"example.com/blog-backend/internal/store"
)

func main() {
	h := api.New(store.NewMemory())
	mux := api.NewMux(h)

	log.Println("listening on :8080")
	if err := http.ListenAndServe(":8080", mux); err != nil {
		log.Fatal(err)
	}
}
