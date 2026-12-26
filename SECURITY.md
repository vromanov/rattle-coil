# Security

## Report a problem in private

Open the **Security** tab of this repository and choose **Report a vulnerability**. Only the maintainers see the
report. Don't open a public issue for a security problem.

Say what you ran, what happened, and which version or commit you used. The maintainer,
[@vromanov](https://github.com/vromanov), answers in the report. Only the newest release, and `main`, get fixes.

The most serious report is that `coil` says `proved` for something that isn't.

## What to know

- The compiler and the prover come from a port of Rattle whose sources nobody here has reviewed in full. `coil` runs
  them in a Windows AppContainer without network, which can read the toolchain and change only its own stages.
  [How](docs/design/answers-and-sandbox.md#the-sandbox).
- `coil` trusts the records in its home folder. Someone with your rights who changes both an output and its record is
  not caught.
- The programs are not signed. Check a download against `SHA256SUMS`.
- `coil exe` proves nothing. Build a program with `coil build` too.

## What the proofs cover

A build proves the promises written in the source, for the Linux build of the code. It doesn't cover anything that no
promise says, a Windows `.exe`, Windows, the hardware, or the prover's own correctness.

Of `coil` itself the order of the steps, the decision to skip a step and the order of the crates are proved. The
program around these is not.
