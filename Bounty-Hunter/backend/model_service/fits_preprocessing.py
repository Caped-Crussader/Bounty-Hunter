"""Turns uploaded Kepler FITS files into the views AstroNet expects."""
import os
import tempfile


def fits_files_to_features(uploads, period, t0, duration):
    """Return {'global_view': (1, 2001) array, 'local_view': (1, 201) array}."""
    from astronet.data import preprocess
    from light_curve import kepler_io

    with tempfile.TemporaryDirectory() as directory:
        paths = []
        for index, upload in enumerate(uploads):
            # Never build the path from the client's filename: it may contain "../".
            path = os.path.join(directory, 'upload_{}.fits'.format(index))
            upload.save(path)
            paths.append(path)
        all_time, all_flux = kepler_io.read_kepler_light_curve(paths)

    time, flux = preprocess.process_light_curve(all_time, all_flux)
    time, flux = preprocess.phase_fold_and_sort_light_curve(time, flux, period, t0)
    return {
        'global_view': preprocess.global_view(time, flux, period).reshape(1, -1),
        'local_view': preprocess.local_view(time, flux, period, duration).reshape(1, -1),
    }
