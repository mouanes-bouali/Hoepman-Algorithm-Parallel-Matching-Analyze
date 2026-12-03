CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra
OPENMP_FLAGS ?= -fopenmp
PROJECT_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))

ifeq ($(OS),Windows_NT)
EXE_EXT := .exe
else
EXE_EXT :=
endif

PROGRAM := graph_analyzer$(EXE_EXT)
GENERATOR_TEST := Tests/test_generator$(EXE_EXT)
GREEDY_TEST := Tests/test_greedy_matching$(EXE_EXT)
HOEPMAN_TEST := Tests/test_hoepman$(EXE_EXT)
HEADERS := graph.hpp analyzeStats.hpp

.PHONY: all build run analyze generate generate-local test test-algorithms \
	test-generator test-all

all: build

build: $(PROGRAM)

$(PROGRAM): graphAnalyzer.cpp graphGenerator.cpp hoepmanAlgortihm.cpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $(OPENMP_FLAGS) graphAnalyzer.cpp \
		$(LDFLAGS) $(OPENMP_FLAGS) $(LDLIBS) -o $@

run:
	$(MAKE) --no-print-directory -C "$(PROJECT_DIR)" analyze

analyze: $(PROGRAM)
	./$(PROGRAM) --analyze

generate:
	$(MAKE) --no-print-directory -C "$(PROJECT_DIR)" generate-local

generate-local: $(PROGRAM)
	./$(PROGRAM) --generate

$(GENERATOR_TEST): Tests/testGraphGenerator.cpp Tests/catch.hpp graphGenerator.cpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) Tests/testGraphGenerator.cpp \
		$(LDFLAGS) $(LDLIBS) -o $@

$(GREEDY_TEST): Tests/testgreedymatching.cpp Tests/catch.hpp greedyMatching.cpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) Tests/testgreedymatching.cpp \
		$(LDFLAGS) $(LDLIBS) -o $@

$(HOEPMAN_TEST): Tests/testHoepman.cpp Tests/catch.hpp hoepmanAlgortihm.cpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $(OPENMP_FLAGS) Tests/testHoepman.cpp \
		$(LDFLAGS) $(OPENMP_FLAGS) $(LDLIBS) -o $@

test: test-algorithms

test-algorithms: $(GREEDY_TEST) $(HOEPMAN_TEST)
	./$(GREEDY_TEST)
	./$(HOEPMAN_TEST)

test-generator: $(GENERATOR_TEST)
	./$(GENERATOR_TEST)

test-all: test-algorithms test-generator
