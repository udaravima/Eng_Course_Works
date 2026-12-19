CFLAGS = -std=gnu11 -Wall -Wextra -Werror -O1 -g \
         -fsanitize=address,undefined -fno-sanitize-recover=undefined

test: test_lab03
	./test_lab03

test_lab03: fsm.c test_lab03.c fsm.h
	$(CC) $(CFLAGS) -o $@ fsm.c test_lab03.c

clean:
	rm -f test_lab03
