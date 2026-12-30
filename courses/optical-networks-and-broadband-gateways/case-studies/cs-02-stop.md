# A loud warning hides a quiet stop

A phone joins Wi-Fi but gets no network address. A radio warning at second 9 catches the eye. A wired laptop has the same problem. Both depend on the address service. It stopped at second 8.

Run [lab 7](../labs/lab-07-logs/README.md). Add `(10, "address", "start")` to the first list. Change its expected result to `start`. Leave the radio warning in place. A restart changes the reported state. To confirm recovery, check whether a new laptop receives an address. The log alone cannot explain why the program stopped.
