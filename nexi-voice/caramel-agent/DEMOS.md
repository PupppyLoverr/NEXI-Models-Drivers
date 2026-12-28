# Demo audio

`teacher-*` files are Caramel-2 teacher references; augmented male and female references use the validated fp16 fast path rather than bit-exact CPU inference. `student-*` files are the fast packaged imitations. `stock-female-*` is the unmodified Piper LJ Speech comparison. `*-hard.wav` files use the same harder generalization sentence across teacher, student, and stock voices. `agent-*-memory-*` files are two-turn memory demonstrations: the user says the project is called Solyra, then asks what it is called. `agent-*-reply-*` files are complete agent replies to WAV-input benchmark questions.

The agent replies and memory demos use the quality brain on two Linux CPU
cores, with spoken-text normalization enabled. Download or play each WAV
individually; no archive is needed.

- [agent-female-memory-name](demos/agent-female-memory-name.wav)
- [agent-female-memory-recall](demos/agent-female-memory-recall.wav)
- [agent-female-reply-0](demos/agent-female-reply-0.wav)
- [agent-female-reply-1](demos/agent-female-reply-1.wav)
- [agent-female-reply-2](demos/agent-female-reply-2.wav)
- [agent-male-memory-name](demos/agent-male-memory-name.wav)
- [agent-male-memory-recall](demos/agent-male-memory-recall.wav)
- [agent-male-reply-0](demos/agent-male-reply-0.wav)
- [agent-male-reply-1](demos/agent-male-reply-1.wav)
- [agent-male-reply-2](demos/agent-male-reply-2.wav)
- [stock-female-0](demos/stock-female-0.wav)
- [stock-female-1](demos/stock-female-1.wav)
- [stock-female-2](demos/stock-female-2.wav)
- [stock-female-hard](demos/stock-female-hard.wav)
- [student-female-0](demos/student-female-0.wav)
- [student-female-1](demos/student-female-1.wav)
- [student-female-2](demos/student-female-2.wav)
- [student-female-3](demos/student-female-3.wav)
- [student-female-hard](demos/student-female-hard.wav)
- [student-male-0](demos/student-male-0.wav)
- [student-male-1](demos/student-male-1.wav)
- [student-male-2](demos/student-male-2.wav)
- [student-male-3](demos/student-male-3.wav)
- [student-male-hard](demos/student-male-hard.wav)
- [teacher-female-0](demos/teacher-female-0.wav)
- [teacher-female-1](demos/teacher-female-1.wav)
- [teacher-female-2](demos/teacher-female-2.wav)
- [teacher-female-hard](demos/teacher-female-hard.wav)
- [teacher-male-0](demos/teacher-male-0.wav)
- [teacher-male-1](demos/teacher-male-1.wav)
- [teacher-male-2](demos/teacher-male-2.wav)
- [teacher-male-hard](demos/teacher-male-hard.wav)
