// Core: Misc/Build.h
#pragma once
// the build tool gives these numbers to every file. build.sh does it as well: editor = Development, game = Shipping
#if !defined(UE_BUILD_DEBUG) || !defined(UE_BUILD_DEVELOPMENT) || !defined(UE_BUILD_TEST) || !defined(UE_BUILD_SHIPPING) || !defined(UE_GAME) || !defined(UE_EDITOR) || !defined(WITH_EDITOR) || !defined(WITH_EDITORONLY_DATA) || !defined(WITH_ENGINE)
#error "the build tool defines UE_BUILD_..., UE_GAME, UE_EDITOR, WITH_EDITOR, WITH_EDITORONLY_DATA, WITH_ENGINE: use build.sh"
#endif
#ifndef WITH_METADATA
#define WITH_METADATA (WITH_EDITORONLY_DATA && WITH_EDITOR)
#endif
#define UE_SERVER 0
#define WITH_SERVER_CODE 1
#define IS_PROGRAM 0
#define IS_MONOLITHIC UE_GAME
#define WITH_COREUOBJECT 1
#define WITH_RELOAD WITH_EDITOR
#define WITH_LIVE_CODING WITH_EDITOR
#define USING_CODE_ANALYSIS 0
#if UE_BUILD_SHIPPING
#define DO_GUARD_SLOW 0
#define DO_CHECK 0
#define DO_ENSURE 0
#define STATS 0
#define NO_LOGGING 1
#define ENABLE_DRAW_DEBUG 0
#else
#define DO_GUARD_SLOW 0
#define DO_CHECK 1
#define DO_ENSURE 1
#define STATS 1
#define NO_LOGGING 0
#define ENABLE_DRAW_DEBUG 1
#endif
#define USE_LOGGING_IN_SHIPPING 0
#define ENABLE_LOW_LEVEL_MEM_TRACKER 0
