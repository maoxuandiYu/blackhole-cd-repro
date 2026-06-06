CXX ?= g++
CXXFLAGS ?= -O3 -std=c++11 -Wall
LDFLAGS ?= -static -static-libgcc -static-libstdc++

SOURCES := src/Dim.cpp \
	src/blackHoleNode.cpp \
	src/main.cpp \
	src/memoryManager.cpp \
	src/nodeCollection.cpp \
	src/octTree.cpp

TARGET := blackhole.exe

ifeq ($(OS),Windows_NT)
	CLEAN_COMMAND := cmd /C del /Q
else
	CLEAN_COMMAND := rm -f
endif

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(SOURCES)
	$(CXX) $(CXXFLAGS) $(SOURCES) $(LDFLAGS) -o $(TARGET)

clean:
	-$(CLEAN_COMMAND) $(TARGET)
