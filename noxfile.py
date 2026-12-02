import nox

check_files: list[str] = ['noxfile.py', 'src/', 'tests/']


@nox.session()
def build(session: nox.Session) -> None:
    """Build source and binary (wheel) packages."""
    session.install('build')
    session.run('python', '-m', 'build')


@nox.session()
def lint(session: nox.Session) -> None:
    """Check code for linter warnings and formatting issues."""
    session.install('ruff >= 0.15')
    session.run('ruff', 'check', *check_files)
    session.run('ruff', 'format', '--diff', *check_files)


@nox.session()
def typecheck(session: nox.Session) -> None:
    """Check code for type errors."""
    session.install('.[tests,typing,typechecking]', 'nox')
    session.run('mypy', *check_files)
    session.run('pyrefly', 'check', *check_files)
    session.run('ty', 'check', *check_files)


@nox.session()
def test(session: nox.Session) -> None:
    """Run test cases and record the test coverage."""
    session.install('.[yaml,tests]')
    # Run the test cases and report the test coverage.
    package = 'asciinema_scripted'
    session.run(
        'python3',
        '-m',
        'pytest',
        f'--cov={package}',
        '--pyargs',
        package,
        './tests',
        *session.posargs,
    )
    # Ensure that regression test outputs have not changed.
    session.run(
        'git', 'diff', '--exit-code', '--stat', 'tests/', external=True
    )
