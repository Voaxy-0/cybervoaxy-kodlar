# guvenli_bellek - MIT, CyberVoaxy
CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2 -Wformat=2 -Wconversion
CPPFLAGS = -I.
LDFLAGS =

# Git Bash'ten çağrılan MSYS2 make'e OS ortam değişkeni ulaşmayabilir.
ifneq ($(OS),Windows_NT)
  ifneq (,$(findstring MINGW,$(shell uname -s))$(findstring MSYS,$(shell uname -s)))
    OS := Windows_NT
    # Aynı durumda TMP/TEMP de boş gelir ve gcc geçici dosya açamaz.
    ifeq ($(TMP)$(TEMP),)
      export TMP := .
      export TEMP := .
    endif
  endif
endif

ifeq ($(OS),Windows_NT)
  EXE := .exe
  # MinGW: ek DLL istemeyen exe
  LDFLAGS += -static
else
  EXE :=
  CXXFLAGS += -fstack-protector-strong
  ifeq ($(shell uname -s),Linux)
    CPPFLAGS += -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=2
  endif
endif

BIN := guvenli_bellek$(EXE)
TEST := test_guvenli_bellek$(EXE)
HDR := guvenli_bellek.hpp

SAN_FLAGS := -std=c++17 -Wall -Wextra -Wpedantic -Werror -Wformat=2 -Wconversion \
             -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer

.PHONY: all test sanitize clean

all: $(BIN)

$(BIN): guvenli_bellek.cpp $(HDR)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -o $@ guvenli_bellek.cpp $(LDFLAGS)

$(TEST): tests/test_guvenli_bellek.cpp $(HDR)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -o $@ tests/test_guvenli_bellek.cpp $(LDFLAGS)

test: $(BIN) $(TEST)
	./$(TEST)
	sh tests/test_cli.sh ./$(BIN)

ifeq ($(OS),Windows_NT)
sanitize:
	@echo "sanitize: MinGW'de ASan/UBSan yok. Linux, macOS veya WSL kullanin."
	@exit 1
else
sanitize:
	$(CXX) -I. $(SAN_FLAGS) -o guvenli_bellek_san guvenli_bellek.cpp
	$(CXX) -I. $(SAN_FLAGS) -o test_san tests/test_guvenli_bellek.cpp
	./test_san
	sh tests/test_cli.sh ./guvenli_bellek_san
endif

clean:
	rm -f guvenli_bellek guvenli_bellek.exe test_guvenli_bellek test_guvenli_bellek.exe guvenli_bellek_san test_san test_dosya.tmp test_cli.tmp
