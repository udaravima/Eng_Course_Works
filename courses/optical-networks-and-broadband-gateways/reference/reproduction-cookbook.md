# Repeat a fault on a laptop

Work from the course folder. Run each command separately.

```sh
python3 labs/lab-03-registration/solution/test_lab.py
python3 labs/lab-04-service/solution/test_lab.py
python3 labs/lab-08-diagnosis/solution/test_lab.py
```

1. Pick the history ending at O5. Record `check service`.
2. Pick socket 2 with label 20. Record `unmapped`. Compare socket 1 with the same label.
3. Assume the laptop can now reach both addresses but cannot look up a name. Find the row that returns `name`. This is a second fault. Changing the socket again would tell you little.

Keep each observation next to its time. Write down which facts came from the model and which you assumed.
