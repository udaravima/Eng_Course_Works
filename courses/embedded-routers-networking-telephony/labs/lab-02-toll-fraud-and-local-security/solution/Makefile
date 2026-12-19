CFLAGS = -std=gnu11 -Wall -Wextra -Werror -O1 -g \
         -fsanitize=address,undefined -fno-sanitize-recover=undefined

test: test_lab02
	./test_lab02

test_lab02: security.c test_lab02.c security.h
	$(CC) $(CFLAGS) -o $@ security.c test_lab02.c

clean:
	rm -f test_lab02
