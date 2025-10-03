# check_latest_ckpt.py
import tensorflow as tf
from tensorflow.python import pywrap_tensorflow

ckpt_dir = "/workspace/astronet/model"
latest = tf.train.latest_checkpoint(ckpt_dir)
print("Latest checkpoint:", latest)
reader = pywrap_tensorflow.NewCheckpointReader(latest)
for name in sorted(reader.get_variable_to_shape_map().keys()):
    print(name, reader.get_tensor(name).dtype, reader.get_tensor(name).shape)
