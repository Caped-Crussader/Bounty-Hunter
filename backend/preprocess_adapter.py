import os
import sys
import tempfile
from typing import List, Dict, Any

class PreprocessUnavailable(Exception):
    pass

_preprocess = None
try:
    # Ensure local exoplanet-ml package dir is on sys.path
    repo_root = os.path.dirname(__file__)  # backend/
    local_exoplanet_ml = os.path.join(repo_root, 'exoplanet-ml')
    if os.path.isdir(local_exoplanet_ml):
        sys.path.insert(0, local_exoplanet_ml)
    # Also make backend itself importable
    sys.path.insert(0, repo_root)
    # Try to import the preprocessing utilities using package names from the repo
    from astronet.data import preprocess as _preprocess
except Exception:
    _preprocess = None


def fits_files_to_features(fits_files: List[Any], period: float, t0: float, duration: float) -> Dict[str, Any]:
    """Convert uploaded FITS files (list of file-like objects) to features dict.

    The returned dict should match what `astronet.predict.process_single_tce_from_params`
    returns: e.g. {'global_view': np.array([..]), 'local_view': np.array([..])}
    """
    if _preprocess is None:
        raise PreprocessUnavailable("Preprocessing package (astronet/exoplanet-ml) not importable. Ensure dependencies like astropy are installed in the environment or run model_service with the full ML dependencies.")

    # Write uploaded files to a temporary directory and call kepler_io.read_kepler_light_curve
    with tempfile.TemporaryDirectory() as td:
        paths = []
        for idx, f in enumerate(fits_files):
            filename = os.path.join(td, f.filename or f'upload_{idx}.fits')
            # If UploadFile from FastAPI, use .read(); otherwise assume file-like
            try:
                content = f.file.read()
            except Exception:
                # fallback: try bytes-like
                content = f.read()
            with open(filename, 'wb') as out:
                out.write(content)
            paths.append(filename)

        # The preprocess functions expect a kepler_data_dir and kepid; we can't replicate that exactly
        # Instead we'll call the low-level functions in preprocess: process_light_curve, phase_fold_and_sort_light_curve, global_view/local_view
        # import kepler_io from the repo's light_curve package
        try:
            from light_curve import kepler_io
        except Exception:
            # if not importable via package name, try relative path import by adding local_exoplanet_ml to sys.path
            if os.path.isdir(local_exoplanet_ml):
                sys.path.insert(0, local_exoplanet_ml)
            from light_curve import kepler_io
        # Attempt to read light curve directly from filenames
        all_time, all_flux = kepler_io.read_kepler_light_curve(paths, check_existence=False)

        time, flux = _preprocess.process_light_curve(all_time, all_flux)
        time, flux = _preprocess.phase_fold_and_sort_light_curve(time, flux, float(period), float(t0))

        features = {}
        # By default include both views if available
        try:
            global_view = _preprocess.global_view(time, flux, float(period))
            features['global_view'] = global_view.reshape((1,)+global_view.shape)
        except Exception:
            pass
        try:
            local_view = _preprocess.local_view(time, flux, float(period), float(duration))
            features['local_view'] = local_view.reshape((1,)+local_view.shape)
        except Exception:
            pass

        if not features:
            raise RuntimeError('Failed to generate any features from uploaded FITS files')

        return features
