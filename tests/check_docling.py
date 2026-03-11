import inspect
from docling.document_converter import DocumentConverter

converter = DocumentConverter()
print("DocumentConverter.convert signature:")
print(inspect.signature(converter.convert))

print("\nDocumentConverter.convert_string signature:")
if hasattr(converter, 'convert_string'):
    print(inspect.signature(converter.convert_string))
else:
    print("convert_string method not found.")

from docling.datamodel.base_models import InputFormat
print("\nInputFormat members:")
print([m.name for m in InputFormat])
