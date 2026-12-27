"""Developer CLI for declarative ARGUS skills. Never installs or runs a skill."""
import argparse
from pathlib import Path
from .automation import ALLOWED_ACTIONS,Skill,Workflow,read_skill,encode_skill,steps


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("actions",help="List supported read-only actions")
    validate=sub.add_parser("validate",help="Validate and show a local manifest")
    validate.add_argument("manifest",type=Path)
    verify=sub.add_parser("verify",help="Verify exact signed manifest bytes against a separately trusted public key fingerprint")
    verify.add_argument("manifest",type=Path)
    verify.add_argument("--signature",type=Path,required=True)
    verify.add_argument("--public-key",type=Path,required=True)
    verify.add_argument("--fingerprint",required=True)
    create=sub.add_parser("create",help="Write a new validated manifest without overwriting")
    create.add_argument("manifest",type=Path)
    create.add_argument("--name",required=True)
    create.add_argument("--action",action="append",required=True,choices=sorted(ALLOWED_ACTIONS))
    args=parser.parse_args(argv)
    try:
        if args.command=="actions":
            print("\n".join(sorted(ALLOWED_ACTIONS)))
            return 0
        if args.command=="validate":
            skill=read_skill(args.manifest)
            print(f"Valid ARGUS skill v{skill.version}: {skill.name}")
            print("\n".join(steps(skill)))
            return 0
        if args.command=="verify":
            from .skill_signature import verify_manifest
            verified=verify_manifest(args.manifest,args.signature,args.public_key,args.fingerprint)
            print(f"Signature verified: {verified.skill.name}")
            print(f"Manifest SHA-256: {verified.manifest_sha256}")
            print(f"Public key SHA-256: {verified.signer_sha256}")
            print("This verifies bytes against the supplied key, not publisher identity or activation permission.")
            return 0
        skill=Skill(args.name,args.action[0]) if len(args.action)==1 else Workflow(args.name,tuple(args.action))
        if args.manifest.suffix.lower()!=".json":raise ValueError("Choose a .json manifest path.")
        with args.manifest.open("x",encoding="utf-8") as stream:
            stream.write(encode_skill(skill)+"\n")
        print("Validated manifest created. Import and approve inside ARGUS to activate.")
        return 0
    except (OSError,ValueError,TypeError):
        print("Invalid or unavailable manifest. No skill was installed or executed.")
        return 1


if __name__=="__main__":
    raise SystemExit(main())
