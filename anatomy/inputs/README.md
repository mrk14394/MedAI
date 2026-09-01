# Anatomy local input

`run_anatomy_assistant.ps1` reads JPG, PNG, BMP, and WebP files from
`anatomy_images/` by default. For DICOM or TIFF, use the Web/Desktop upload so
the shared normalizer can apply windowing, remove embedded metadata, split
multi-frame inputs, and delete its private raw staging copy before inference.

Every Anatomy result is experimental and requires qualified human review.
