CFLAGS = -std=gnu11 -Wall -Wextra -Werror -O1 -g \
         -fsanitize=address,undefined -fno-sanitize-recover=undefined

test: test_lab04
	./test_lab04

test_lab04: audio_lab.c test_lab04.c audio_lab.h
	$(CC) $(CFLAGS) -o $@ audio_lab.c test_lab04.c -lm

clean:
	rm -f test_lab04
