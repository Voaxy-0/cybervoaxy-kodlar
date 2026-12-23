# guvenli - MIT, CyberVoaxy
CC = gcc
CFLAGS = -std=c11 -Wall -Wextra -Wpedantic -Werror -O2 -Wformat=2 -Wconversion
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
  CFLAGS += -fstack-protector-strong
  ifeq ($(shell uname -s),Linux)
    CPPFLAGS += -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=2
  endif
endif

BIN := guvenli$(EXE)
TEST := test_guvenli_str$(EXE)
LIB := guvenli_str.c
HDR := guvenli_str.h

SAN_FLAGS := -std=c11 -Wall -Wextra -Wpedantic -Werror -Wformat=2 -Wconversion \
             -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer

.PHONY: all test sanitize clean

all: $(BIN)

$(BIN): guvenli.c $(LIB) $(HDR)
	$(CC) $(CPPFLAGS) $(CFLAGS) -o $@ guvenli.c $(LIB) $(LDFLAGS)

$(TEST): tests/test_guvenli_str.c $(LIB) $(HDR)
	$(CC) $(CPPFLAGS) $(CFLAGS) -o $@ tests/test_guvenli_str.c $(LIB) $(LDFLAGS)

test: $(BIN) $(TEST)
	./$(TEST)
	sh tests/test_cli.sh ./$(BIN)

ifeq ($(OS),Windows_NT)
sanitize:
	@echo "sanitize: MinGW'de ASan/UBSan yok. Linux, macOS veya WSL kullanin."
	@exit 1
else
sanitize:
	$(CC) -I. $(SAN_FLAGS) -o guvenli_san guvenli.c $(LIB)
	$(CC) -I. $(SAN_FLAGS) -o test_san tests/test_guvenli_str.c $(LIB)
	./test_san
	sh tests/test_cli.sh ./guvenli_san
endif

clean:
	rm -f guvenli guvenli.exe test_guvenli_str test_guvenli_str.exe guvenli_san test_san test_girdi.tmp
