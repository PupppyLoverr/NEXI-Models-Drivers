import sys

sys.path.insert(0, '/home/ubuntu/caramel_distill')
import evaluate_voice_final

PHRASES = [
    "Can you help me understand why this installation failed?",
    "The backup finished at seven thirty this evening.",
    "I need a clear answer, not a long lecture.",
    "Sometimes the microphone hears its own voice and becomes confused.",
    "Your processor, memory, and operating system all affect performance.",
    "A reliable voice should pronounce difficult consonants cleanly.",
    "When the battery is low, the laptop may slow down.",
    "That result surprised me, but the measurement looks consistent.",
    "We can test Windows first and compare Linux afterward.",
    "Please speak naturally, pause clearly, and keep the rhythm comfortable.",
    "The azure horizon shimmered beyond the jagged mountain ridge.",
    "Six judges quickly fixed the damaged zipper.",
    "Artificial voices often struggle with emotion, emphasis, and timing.",
    "If the demo sounds robotic, we should inspect the training data.",
    "Thank you for waiting while the final validation completes.",
]

if __name__ == '__main__':
    evaluate_voice_final.PHRASES = PHRASES
    evaluate_voice_final.main()
