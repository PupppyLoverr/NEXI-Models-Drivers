import json
from pathlib import Path
from time import perf_counter

from lightning.pytorch.callbacks import Callback, EarlyStopping, ModelCheckpoint
from piper_tts.train import __main__ as cli


class Timings(Callback):
    def on_train_batch_start(self, trainer, pl_module, batch, batch_idx):
        self.started = perf_counter()

    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        print("BATCH", json.dumps({"step": pl_module.true_global_step,
                                   "seconds": perf_counter() - self.started}), flush=True)

    def on_validation_end(self, trainer, pl_module):
        if "val_mel" in trainer.callback_metrics:
            print("VALIDATION", json.dumps({"epoch": trainer.current_epoch,
                                            "sanity": trainer.sanity_checking,
                                            "val_mel": float(trainer.callback_metrics["val_mel"])}), flush=True)


def callbacks():
    checkpoint_dir = Path(__file__).resolve().parent / "piper-finetune/checkpoints"
    return [
        Timings(),
        EarlyStopping(monitor="val_mel", mode="min", min_delta=0.005, patience=6),
        ModelCheckpoint(dirpath=checkpoint_dir, monitor="val_mel", mode="min", save_top_k=1,
                        filename="best-{epoch:03d}-{val_mel:.5f}", save_on_train_epoch_end=False,
                        auto_insert_metric_name=False, enable_version_counter=False),
        ModelCheckpoint(dirpath=checkpoint_dir, monitor=None, save_top_k=1, every_n_epochs=1,
                        filename="last", enable_version_counter=False),
    ]


if __name__ == "__main__":
    cli._default_callbacks = callbacks
    cli.main()
