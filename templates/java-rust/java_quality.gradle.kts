// Drop into your Java Gradle build (pairs with Rust workspace lints and scripts/gate_check.py).
// Recommended plugins: net.ltgt.errorprone, com.github.spotbugs, com.diffplug.spotless

tasks.withType<JavaCompile>().configureEach {
    options.compilerArgs.addAll(
        listOf(
            "-Werror",
            "-Xlint:all",
            "-Xlint:-processing",
        )
    )
}

tasks.withType<Test>().configureEach {
    useJUnitPlatform()
    // Mandatory when testing JNI bridges: catches local-ref leaks, pending exceptions, bad pointers.
    jvmArgs("-Xcheck:jni")
    // Enable native access strictly for your bridge package when using Java 22+ Panama FFM:
    // jvmArgs("--enable-native-access=ALL-UNNAMED")
}

// Add an ArchUnit test enforcing that ONLY `..ffi..` classes call native/JNI/Panama APIs:
// noClasses().that().resideOutsideOfPackage("..ffi..")
//     .should().dependOnClassesThat().resideInAnyPackage("java.lang.foreign..")
