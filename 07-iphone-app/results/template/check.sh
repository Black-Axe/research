# Type-checks the app against the iOS simulator SDK.
mkdir -p .build/cache
TMPDIR="$PWD/.build" "/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc" -sdk "/Applications/Xcode.app/Contents/Developer/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk" -typecheck -parse-as-library -disable-sandbox \
  -module-cache-path .build/cache -target arm64-apple-ios17.0-simulator $(find App -name "*.swift") && echo OK
