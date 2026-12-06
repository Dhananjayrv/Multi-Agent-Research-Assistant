# Makefile for MARA Frontend

.PHONY: help install dev build preview lint format typecheck test test-ui clean

# Default target
help:
	@echo "Available targets:"
	@echo "  install     - Install dependencies"
	@echo "  dev         - Start development server"
	@echo "  build       - Build for production"
	@echo "  preview     - Preview production build"
	@echo "  lint        - Run ESLint"
	@echo "  format      - Format with Prettier"
	@echo "  typecheck   - Run TypeScript type checking"
	@echo "  test        - Run unit tests"
	@echo "  test-ui     - Run tests with UI"
	@echo "  clean       - Clean build artifacts"

# Install dependencies
install:
	npm ci

# Development server
dev:
	npm run dev

# Build for production
build:
	npm run build

# Preview production build
preview:
	npm run preview

# Linting
lint:
	npm run lint

# Formatting
format:
	npm run format

# Type checking
typecheck:
	npm run typecheck

# Testing
test:
	npm run test

test-ui:
	npm run test:ui

# Clean
clean:
	rm -rf node_modules dist build .turbo .vite .next .cache coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# Lint all
lint-all: lint typecheck

# CI pipeline
ci: install lint-all test build