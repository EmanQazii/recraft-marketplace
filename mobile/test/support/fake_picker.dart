import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker_platform_interface/image_picker_platform_interface.dart';

/// Stands in for the photo gallery: picks one real (tiny) file.
class FakePicker extends ImagePickerPlatform {
  FakePicker(this.path);

  final String path;

  @override
  Future<List<XFile>> getMultiImageWithOptions({
    MultiImagePickerOptions options = const MultiImagePickerOptions(),
  }) async => [XFile(path)];
}

/// Makes a tiny photo in a temporary folder and puts [FakePicker] in place for the test.
String useFakePhoto(String name) {
  final dir = Directory.systemTemp.createTempSync('recraft');
  addTearDown(() {
    try {
      dir.deleteSync(recursive: true);
    } on FileSystemException {
      // Windows may still hold the file open; the system cleans its temp folder.
    }
  });
  final photo = File('${dir.path}/$name')..writeAsBytesSync(List.filled(64, 1));
  final picker = ImagePickerPlatform.instance;
  ImagePickerPlatform.instance = FakePicker(photo.path);
  addTearDown(() => ImagePickerPlatform.instance = picker);
  return photo.path;
}
