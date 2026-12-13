import random

import pytest

from sudoku_api.domain import Difficulty, Grid
from sudoku_api.services.generator import PuzzleGenerator, build_base_grid
from sudoku_api.services.validator import is_complete


@pytest.fixture
def generator() -> PuzzleGenerator:
    return PuzzleGenerator()


def count_clues(grid: Grid) -> int:
    return sum(1 for row in grid.cells for value in row if value != 0)


def test_base_grid_is_a_valid_sudoku():
    assert is_complete(Grid(build_base_grid()))


def test_solution_is_a_valid_9x9_sudoku(generator):
    solution = generator.generate_solution()
    assert len(solution.cells) == 9
    assert all(len(row) == 9 for row in solution.cells)
    assert is_complete(solution)


def test_solutions_differ_between_calls(generator):
    assert generator.generate_solution() != generator.generate_solution()


def test_seeded_generators_give_the_same_output():
    first = PuzzleGenerator(random.Random(42)).generate_solution()
    second = PuzzleGenerator(random.Random(42)).generate_solution()
    assert first == second


def test_many_random_solutions_are_all_valid(generator):
    for _ in range(200):
        assert is_complete(generator.generate_solution())


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_puzzle_has_the_right_number_of_clues(generator, difficulty):
    puzzle = generator.generate(difficulty)
    assert count_clues(puzzle.puzzle) == 81 - difficulty.cells_to_remove


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_solution_is_valid(generator, difficulty):
    assert is_complete(generator.generate(difficulty).solution)


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_clues_match_the_solution(generator, difficulty):
    puzzle = generator.generate(difficulty)
    for r in range(9):
        for c in range(9):
            clue = puzzle.puzzle.at(r, c)
            if clue != 0:
                assert clue == puzzle.solution.at(r, c)


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_puzzle_echoes_the_requested_difficulty(generator, difficulty):
    assert generator.generate(difficulty).difficulty is difficulty


def test_generating_does_not_modify_the_solution(generator):
    puzzle = generator.generate(Difficulty.HARD)
    assert count_clues(puzzle.solution) == 81
